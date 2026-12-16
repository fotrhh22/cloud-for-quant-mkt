"""Validate the reviewed public lab catalog and regenerate its Markdown/CSV report.

No network, model calls or database writes. Membership is curated, never inferred
from a name match by this script. The JSON is the authoritative review artifact.
"""
import csv
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'data/research_labs.json'


def main():
    data = json.loads(CATALOG.read_text())
    organizations = data['organizations']
    universities = data['universities']
    university_by_id = {u['university_id']: u for u in universities}
    assert len(university_by_id) == 35
    assert len({o['id'] for o in organizations}) == len(organizations)
    assert sum(u['faculty_attempted'] for u in universities) == data['source_crawl']['faculty_attempted']
    roster_path = ROOT / 'data/lab_discovery/roster.json'
    roster_ids = {f['id'] for f in json.loads(roster_path.read_text())} if roster_path.exists() else None
    for org in organizations:
        assert org['university_id'] in university_by_id
        assert org['evidence_url'] and urlparse(org['evidence_url']).scheme in ('http', 'https')
        if org['verification_status'].startswith('official_'):
            assert org['official_site_url'] and org['research_focus_source_url']
        if org['verification_status'] in ('unresolved', 'organization_known_site_unresolved'):
            assert org['official_site_url'] is None
        links = org['faculty_in_directory']
        assert len({f['faculty_id'] for f in links}) == len(links)
        for faculty in links:
            assert faculty['source_url'] and faculty['role'] and faculty['temporal_status']
            assert roster_ids is None or faculty['faculty_id'] in roster_ids
        assert all(m['content_review'] in ('link_only', 'text_reviewed') for m in org['materials'])
        review = org.get('web_review')
        if review:
            assert review['search_performed'] and review['search_queries']
            assert review['gemini_api_called'] is False
            assert len({(p['name'], p['role']) for p in review['people']}) == len(review['people'])
            for person in review['people']:
                assert urlparse(person['source_url']).scheme in ('http', 'https')
                if person['faculty_id']:
                    assert any(f['faculty_id'] == person['faculty_id'] for f in links)
                    assert roster_ids is None or person['faculty_id'] in roster_ids

    scopes = Counter(o['scope'] for o in organizations)
    statuses = Counter(o['verification_status'] for o in organizations)
    linked_ids = {f['faculty_id'] for o in organizations for f in o['faculty_in_directory']}
    link_count = sum(len(o['faculty_in_directory']) for o in organizations)
    core = [o for o in organizations if o['scope'] == 'core' and o['verification_status'].startswith('official_')]
    crawl = data['source_crawl']
    failed = [f for u in universities for f in u['all_profile_urls_failed']]
    scope_labels = {'core': '마케팅 핵심', 'adjacent': '인접 분야', 'candidate': '후보', 'shared_facility': '공용 실험 시설', 'external_affiliation': '외부 연계', 'historical': '과거 기록'}
    status_labels = {'official_page_confirmed': '공식 HTML 확인', 'official_web_confirmed': '공식 웹 자료 확인·직접 크롤링 차단', 'organization_known_site_unresolved': '존재 근거 확보·전용 사이트 미확인', 'unresolved': '미확정', 'historical_only': '과거 기록만 확인'}
    lines = [
        '# 연구실·센터 조사', '', f"확인일: {data['checked_on']}. 기존 교수 명단에서 출발한 1차 조사다. 프론트엔드·Neon에는 아직 반영하지 않았다.", '',
        '## 조사 범위와 결과', '',
        f"35개 대학의 교수 {crawl['faculty_attempted']}명, 공식·개인 페이지 {crawl['profile_urls_attempted']}개 주소를 시도했다. {crawl['profile_urls_readable']}개 페이지를 읽었고, 교수 {crawl['faculty_with_readable_profile']}명은 최소 한 페이지를 확보했다. {len(failed)}명은 모든 대상 페이지 접근에 실패했다. 여기서 추출한 연구 조직 관련 링크 {crawl['candidate_links']}개를 선별하고 공식 연구실·센터 페이지 및 대학 목록으로 보완했다.", '',
        f"검토 목록 {len(organizations)}개 중 공식 페이지·웹 자료로 확인한 항목 {sum(n for s,n in statuses.items() if s.startswith('official_'))}개. 그중 기본 마케팅 목록으로 제안하는 항목은 {len(core)}개다. 나머지는 인접 분야·시설·외부 연계 또는 미확정/과거 기록으로 구분한다. 공식 페이지 존재는 현재 운영·모든 구성원 최신성의 보장이 아니다.", '',
        f"명시적 역할 근거가 있는 교수 연결은 {link_count}건, 고유 교수 {len(linked_ids)}명이다. 이 숫자는 전체 구성원 수가 아니다. 외부 대학의 fellow도 포함할 수 있으며, 이름 발견·공저·행사 참석·연구비 지원만으로 구성원으로 연결하지 않았다. 교수 소속·직급은 이번 조사에서 변경하지 않았다.", '',
        '| 구분 | 항목 수 |', '| --- | ---: |',
        *[f'| {scope_labels[k]} | {v} |' for k,v in scopes.items()], '',
        '**한계:** 접근 실패 27명, 차단된 조직 페이지, 페이지네이션 일부, 갱신되지 않은 팀 소개가 남아 있다. 따라서 35개 대학·331명을 대상으로 조사했다는 뜻이며 모든 연구실과 참여자를 빠짐없이 확정했다는 뜻은 아니다. 조직이 확인되지 않은 대학을 “연구실 없음”으로 처리하지 않는다.', '',
        '## 대학별 조사 현황', '', '| 대학 / 경영대학 | 교수 페이지 확보 / 대상 | 현재 핵심 항목 | 전체 검토 항목 |', '| --- | ---: | ---: | ---: |',
    ]
    for u in universities:
        lines.append(f"| {u['name']} · {u['business_school']} | {u['faculty_with_readable_profile']} / {u['faculty_attempted']} | {u['current_core_organizations']} | {len(u['organization_ids'])} |")
    if data.get('supplementary_web_review'):
        supplement = data['supplementary_web_review']
        conflicts = [o for o in organizations if o.get('web_review', {}).get('operating_status') == 'conflicting_official_leadership_sources']
        lines += ['', '## 추가 웹 검색 조사', '',
                  f"{supplement['checked_on']}에 {supplement['organizations_searched']}개 조직 각각 이름·대학·faculty/director/team 검색을 수행하고 후속 검색 {supplement['followup_searches']}건 및 공식 HTML 재확인으로 보완했다. Gemini API·Google Search Grounding API 호출은 0회다. 각 조직의 실제 검색어는 JSON의 `web_review.search_queries`에 저장했다.", '',
                  f"{supplement['organizations_with_named_people']}개 조직에서 이름과 역할 근거를 추가로 정리했다. 기록은 {supplement['people_entries']}건이며 중복 인물, 교수 외 책임자·연구원, 설립자·과거 역할을 포함하므로 교수 수나 현재 전체 구성원 수로 해석하면 안 된다. 기존 Directory 연결은 {supplement['new_directory_links']}건 늘었다. 과거·임기 미확인 연결도 시점을 명시한다.", '',
                  '현재 운영은 웹페이지 존재만으로 단정하지 않았다. 직접적인 최근 활동 근거가 있는 경우에만 날짜/기간을 덧붙이고, 나머지는 공식 목록·페이지 확인 수준으로 남겼다. 구성원은 전체 명부의 일부만 검증한 경우가 있으며, 원래 명단 밖의 교수도 이름·역할·출처를 저장하되 새 Faculty 레코드는 만들지 않았다.', '',
                  '공식 책임자 명단 충돌: ' + ', '.join(o['name'] for o in conflicts) + '. 두 공식 페이지의 이름이 다른 상태를 기록했으며 임의로 한쪽을 확정하지 않았다.', '',
                  '동명이인 연결은 이름과 대학을 함께 확인했다. 예를 들어 CMU Integrated Innovation Institute의 디자인 교수 Eric Anderson은 Kellogg 마케팅 교수 Eric Anderson에 연결하지 않았다. 기존에 별도 근거로 검증된 외부 fellow 관계는 유지했다.']
    lines += ['', '## 전체 검토 목록', '', '각 항목의 자료 링크는 공개 페이지에서 확인한 링크다. `link_only` 자료는 본문을 내려받아 검토했다는 뜻이 아니다. 전용 사이트를 확보하지 못한 항목에는 추측한 URL 대신 존재 근거를 표시한다. 현재 교수 명단과의 연결이 없는 항목은 연결 미확정으로 둔다.', '']
    for org in sorted(organizations, key=lambda o: (int(o['university_id'][1:]), o['name'])):
        u = university_by_id[org['university_id']]
        lines += [f"### {org['name']}", '',
                  f"{u['name']} · {scope_labels[org['scope']]} · {org['organization_type']} · {status_labels[org['verification_status']]}", '',
                  f"- 공식 사이트/확인 근거: [{org['name']}]({org['official_site_url'] or org['evidence_url']})",
                  f"- {'확인한 방향' if org['research_focus_source_url'] else '참고 방향(현재 사이트 미확인)'}: {org['research_focus_ko']}"]
        faculty = org['faculty_in_directory']
        if faculty:
            names = '; '.join(f"[{f['name']}]({f['source_url']}) ({f['role']}; {f['temporal_status']})" for f in faculty)
            lines.append(f'- Faculty in the directory: {names}')
        else:
            lines.append('- Faculty in the directory: 명시적 구성원 근거와 기존 교수 ID의 연결 미확정')
        resources = org['materials']
        lines.append('- 공개 자료: ' + ('; '.join(f"[{m['label']}]({m['url']}) [{m['content_review']}]" for m in resources) if resources else '별도 자료 링크 미확보'))
        if org['notes']:
            lines.append(f"- 유의사항: {org['notes']}")
        review = org.get('web_review')
        if review:
            lines += [f"- 추가 검색어: `{review['search_queries'][0]}`",
                      f"- 운영 근거 상태: `{review['operating_status']}`. 전체 구성원 명부 확정 여부: 부분 확인."]
            if review['people']:
                lines += ['', '| 추가 확인한 인물 | 역할 | 구분·시점 | Directory 연결 |', '| --- | --- | --- | --- |']
                for person in review['people']:
                    affiliation = f"; {person['affiliation_as_listed']}" if person['affiliation_as_listed'] else ''
                    lines.append(f"| [{person['name']}]({person['source_url']}) | {person['role']} | {person['person_type']}; {person['temporal_status']}{affiliation} | {'연결됨' if person['faculty_id'] else '미연결'} |")
                lines.append('')
            else:
                lines.append('- 추가 확인 인물: 현재 이름·역할 근거 미확보')
            for activity in review['recent_activity']:
                lines.append(f"- 활동 근거: [{activity['description_ko']}]({activity['source_url']}) ({activity['activity_period']})")
            for review_note in review['review_notes']:
                lines.append(f'- 추가 검토 사항: {review_note}')
        lines.append('')
    lines += ['## 교수 페이지 접근 실패', '', '공식·개인 페이지 모두 읽지 못한 교수만 표시한다. 별도 조직 페이지에서 참여 근거가 확인된 교수는 위 목록에 연결될 수 있다.', '', '| 교수 | 대학 | 시도한 주소 |', '| --- | --- | --- |']
    for u in universities:
        for f in u['all_profile_urls_failed']:
            urls = ' · '.join(f'[페이지 {i+1}]({url})' for i,url in enumerate(f['urls']))
            lines.append(f"| {f['name']} | {u['name']} | {urls} |")
    lines += ['', '## 선별 기준과 다음 프론트엔드 연결', '',
              '기본 목록은 `scope=core`이며 `verification_status`가 `official_`로 시작하는 항목이다. 인접 센터와 공용 실험 시설은 별도 필터로 둔다. 미확정 URL·현재 사이트 미확보·과거 기록은 기본 목록에 넣지 않는다. 조직 단위와 상위 institute/initiative는 별도 ID로 유지해 동일 조직을 중복 생성하지 않도록 한다.', '',
              '교수 카드와 같은 레이아웃으로 이름·대학·유형·연구 방향·공식 사이트를 표시하고, 아래 `Faculty in the directory`에 `faculty_in_directory[].faculty_id`로 기존 교수 상세 페이지를 연결한다. `discovered_via`는 발견 경로이므로 참여 교수 목록으로 사용하면 안 된다. 설립자·과거 역할은 현재 구성원과 구분해 표기한다. 아직 UI·DB 변경은 하지 않았다.', '',
              '## 파일·재실행', '',
              '- 기준 데이터: [research_labs.json](../data/research_labs.json). 조직 ID·출처·원래 URL 접근 결과·교수 ID·역할·검토 상태·35개 대학 범위·실패 목록 포함.',
              '- 보고서 재생성/검증: `python3 scripts/report_research_labs.py` (네트워크·DB 호출 없음). CSV는 로컬 `data/lab_discovery/research_labs.csv`에 생성.',
              '- 프로필 재수집: `python3 scripts/discover_research_labs.py --roster data/lab_discovery/roster.json --workers 6`. 명단 JSON은 `id`, `name`, `university_id`, `official_profile_url`, `personal_website`를 갖는 공개 교수 레코드 배열이다. 이번에는 기존 Neon 명단을 읽기 전용으로 내보내 사용했다.',
              '- 조직 페이지 재수집: `python3 scripts/verify_research_lab_sources.py`. 기존 JSON의 공개 주소 및 새 프로필 링크 후보를 확인한다. 이름 일치는 검토 후보일 뿐 자동 구성원 확정이나 기준 JSON 덮어쓰기는 하지 않는다.',
              '- 원문 HTML 텍스트 캐시는 로컬 `data/lab_discovery/pages/*.json.gz`. 사진·PDF·CV 다운로드와 LLM 호출은 하지 않았고 캐시는 Git에 올리지 않는다.', '',
              '### 제외/별도 취급', '', *[f"- {x['candidate']}: {x['reason']}" for x in data['exclusion_notes']], '']
    (ROOT / 'docs/RESEARCH_LABS_SURVEY.md').write_text('\n'.join(lines))
    out = ROOT / 'data/lab_discovery'
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'research_labs.csv').open('w', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(['university', 'name', 'type', 'scope', 'verification', 'official_site', 'evidence', 'research_focus', 'faculty_in_directory', 'materials'])
        for o in organizations:
            writer.writerow([university_by_id[o['university_id']]['name'], o['name'], o['organization_type'], o['scope'], o['verification_status'], o['official_site_url'], o['evidence_url'], o['research_focus_ko'], '; '.join(f['name'] for f in o['faculty_in_directory']), '; '.join(m['url'] for m in o['materials'])])
    print(json.dumps({'reviewed': len(organizations), 'verified_current_core': len(core), 'status': dict(statuses), 'faculty_links': link_count, 'unique_linked_faculty': len(linked_ids), 'all_profile_urls_failed': len(failed), 'supplementary_web_review': data.get('supplementary_web_review')}))


if __name__ == '__main__':
    main()
