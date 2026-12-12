"""Publish an evidence-gated roster from explicit review decisions.

Proposals are never approvals. A person's current appointment and the user-defined
CB/non-CB decision must have explicit selections in review_decisions.json.
Unresolved records stay visible in the audit and never enter the verified export.
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path('data/collection/2026-12-10')
V = ROOT / 'verification'


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def validate_evidence(evidence):
    path = Path(evidence['source_file'])
    content = path.read_text()
    if evidence.get('access_method') == 'official_directory_link_to_profile':
        # A linked official profile can be the primary reference even when its
        # body is blocked. Keep the actual title quotation on its captured source.
        from build_census_audit import matches
        directory = json.loads(content)
        assert any(link['url'] == evidence['url'] and matches(evidence['subject_label'], link.get('text', ''))
                   for link in directory.get('links', [])), ('Missing official profile link', evidence)
        assert evidence['profile_content_status'] == 'not_retrieved'
        validate_evidence(evidence['supporting_evidence'])
        return
    if path.suffix == '.json':
        data = json.loads(content)
        content = data.get('text', content) if isinstance(data, dict) else content
    # Indexed captures use normalized text; locate the precise capture as well.
    captures = json.loads((V / 'web_profile_captures.json').read_text())
    texts = [content] + [x['text'] for x in captures
                        if x['url'] == evidence['url'] and x['raw_evidence_file'] == str(path)]
    assert any(evidence['quote'] in t for t in texts), ('Missing evidence quote', evidence)
    if evidence.get('subject_label'):
        assert any(evidence['subject_label'] in t for t in texts), ('Missing directory subject', evidence)
    assert evidence['url'].startswith(('https://', 'http://')), evidence


def main():
    proposals = json.loads((V / 'proposals.json').read_text())
    decisions = json.loads((V / 'review_decisions.json').read_text())
    # Later manual additions can come from already captured official profiles;
    # they need not pass through the obsolete methodology-proposal scorer.
    proposal_keys = {(p['school'], p['name']) for p in proposals}
    proposals += [dict(school=d['school'], name=d['name']) for d in decisions
                  if (d['school'], d['name']) not in proposal_keys]
    schools = {s['scope_order']: s for s in json.loads(Path('data/faculty_directory_sources.json').read_text())['records']}
    by_key = {(d['school'], d['name']): d for d in decisions}
    assert len(by_key) == len(decisions), 'Duplicate review decision'
    rows = []
    for p in proposals:
        d = by_key.get((p['school'], p['name']), {})
        school = schools[p['school']]
        row = dict(school=p['school'], university=school['university'], business_school=school['business_school'],
                   name=p['name'], checked_on='2026-12-11', capture_batch='2026-12-10',
                   profile_url=d.get('profile_url'), profile_link_status=d.get('profile_link_status'),
                   status=d.get('status', 'pending_evidence'), research_class=d.get('research_class', 'undetermined'),
                   rank=d.get('rank'), current_appointment=d.get('appointment'),
                   research_evidence=d.get('research'), classification_basis=d.get('classification_basis', 'research_methods'), rationale=d.get('rationale', 'Evidence selection not completed'),
                   joint_appointment=d.get('joint_appointment', False), notes=d.get('notes', []))
        if row['status'] == 'verified':
            assert row['rank'] in ('assistant', 'associate', 'full'), row['name']
            assert row['research_class'] == 'quant', row['name']
            assert row['current_appointment'], row['name']
            validate_evidence(row['current_appointment'])
            if row['research_evidence']: validate_evidence(row['research_evidence'])
            else: assert row['classification_basis'] == 'cb_exclusion', row['name']
        rows.append(row)
    verified = [r for r in rows if r['status'] == 'verified']
    # A reviewed shortlist is not proof that every current faculty member was assessed.
    coverage = [dict(school=i, university=s['university'], business_school=s['business_school'],
                     directory_url=s['url'], reviewed_candidates=sum(r['school'] == i for r in rows),
                     verified=sum(r['school'] == i for r in verified),
                     unresolved=sum(r['school'] == i and r['status'] == 'pending_evidence' for r in rows),
                     census_complete=False,
                     census_limitation='Current-directory census and all non-nominated faculty classifications are not independently closed.')
                for i, s in sorted(schools.items())]
    dump(V / 'reviewed_roster.json', rows)
    dump(V / 'verified_roster.json', verified)
    dump(V / 'coverage.json', coverage)
    with (V / 'reviewed_roster.csv').open('w', newline='') as f:
        fields = ['school', 'university', 'business_school', 'name', 'status', 'research_class', 'rank',
                  'profile_url', 'profile_link_status', 'appointment_url', 'research_url', 'rationale', 'notes']
        writer = csv.DictWriter(f, fieldnames=fields); writer.writeheader()
        for row in sorted(rows, key=lambda r: (r['school'], r['name'])):
            writer.writerow({k: row.get(k, '') for k in fields} |
                             dict(appointment_url=(row['current_appointment'] or {}).get('url', ''),
                                  research_url=(row['research_evidence'] or {}).get('url', ''),
                                  notes='; '.join(row['notes'])))
    lines = ['# 35개교 교수 검증 명단', '',
             '검토일: 2026-12-11. 수집 배치: 2026-12-10. 조사 범위는 35개교이며, 현재 소속·직급 확인과 CB 제외 기준을 적용한 명단이다. 학교별 전수 누락 없음 인증 여부는 coverage.json에 별도로 보관한다.', '',
             f'검토 후보 {len(rows)}명 · 현재 소속/직급 확인 및 CB 제외 기준에 따른 Quant {len(verified)}명.', '',
             '정규 Assistant / Associate / Full을 대상으로 한다. 공동 임용은 별도 표시한다. Emeritus·Visiting·Clinical·Teaching·Practice·학생은 대상에서 제외한다.', '',
             '사용자 지정 분류 기준: 마케팅 정규 교수 중 Consumer Behavior를 제외한 교수는 Quant로 포함한다. Strategy도 포함하며 Hybrid 중간 분류나 별도의 방법론 입증 요건을 두지 않는다.', '',
             '| # | 대학 / 경영대학 | 확정 | 보류 |', '| --- | --- | ---: | ---: |']
    for c in coverage:
        lines.append(f"| {c['school']} | {c['university']} / {c['business_school']} | {c['verified']} | {c['unresolved']} |")
    labels = {'assistant': 'Assistant', 'associate': 'Associate', 'full': 'Full'}
    for c in coverage:
        lines.extend(['', f"## {c['school']}. {c['university']} / {c['business_school']}", '',
                      '| 교수 | 현재 직급 | 판정 | 소속 근거 | 연구 근거 |', '| --- | --- | --- | --- | --- |'])
        for r in sorted([r for r in rows if r['school'] == c['school']], key=lambda r: r['name']):
            appointment, research = r['current_appointment'], r['research_evidence']
            person = f"[{r['name']}]({r['profile_url']})" if r['profile_url'] else r['name']
            if r['profile_link_status'] == 'user_provided_http_404': person += ' (수집 시 404)'
            if r['profile_link_status'] == 'not_found_in_official_page_index': person += ' (개별 프로필 주소 미확인)'
            lines.append(f"| {person}{' (joint)' if r['joint_appointment'] else ''} | {labels.get(r['rank'], '미확정')} | {r['status']} / {r['research_class']} | {('[소속 검증 출처](' + appointment['url'] + ')') if appointment else '근거 선택 필요'} | {('[연구](' + research['url'] + ')') if research else '추가 수집 예정'} |")
    lines.extend(['', '## 읽는 방법', '',
                  '- `verified_roster.json`: 현재 소속·직급 확인 후 CB 제외 기준으로 포함한 Quant 교수.',
                  '- `reviewed_roster.json` / CSV: CB 제외 기록을 함께 포함한다.',
                  '- 정확한 원문 인용, 수집 파일, 접근 방식은 JSON의 각 evidence에 보관한다.',
                  '- OpenAlex는 논문 메타데이터 보완용이다. 현재 임용·직급·Quant 여부를 OpenAlex로 확정하지 않는다.',
                  '- 실시간 Neon DB와 프론트엔드 샘플 데이터에는 아직 반영하지 않았다.', ''])
    (V / 'ROSTER.md').write_text('\n'.join(lines))
    print(json.dumps(dict(candidates=len(rows), statuses=dict(Counter(r['status'] for r in rows)), schools=len(coverage)), ensure_ascii=False))


if __name__ == '__main__':
    main()
