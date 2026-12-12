# 저장 HTML 기준 미추출 항목 조사

범위: 일반 HTML 27개 대학, 확보된 교수 페이지 248개. 404인 3명은 제공 여부 판정에서 제외. 새 웹 요청/브라우저/CV 다운로드 없이 저장된 HTML만 확인했다.

이전 수집 결과의 빈 값은 사이트 미제공을 뜻하지 않는다. 원문에 존재함을 확인한 누락과, 저장 HTML에서 확인되지 않은 항목을 구분한다. 후자는 대학 전체 미제공 확정이 아니다.

## 원문에 있음이 확인된 누락

| 항목 | 확인된 누락 |
|---|---|
| 소개/연구 소개 | Stanford GSB: Kwabena Donkor (Research Statement); Stanford GSB: Wesley Hartmann (Research Statement); USC Marshall: Yanhao Wei (Unlabelled introduction); WashU Olin: Yingkang Xie (Unlabelled first-person introduction); WashU Olin: Meng Liu (Unlabelled first-person introduction); WashU Olin: Xiang Hui (Unlabelled first-person introduction) |
| 학력 근거 | USC Marshall: Guangying Chen (Degree evidence in introduction); USC Marshall: Yanhao Wei (Degree evidence in profile); WashU Olin: Yingkang Xie (Degree evidence in introduction); Maryland Smith: Jason Choi (Degree evidence in profile header); Maryland Smith: Roland Rust (Degree evidence in profile) |
| 연구물 | UCLA Anderson: Tai Lam (Research); UCLA Anderson: Robert Zeithammer (REFEREED PUBLICATIONS / OTHER PUBLICATIONS); Arizona Eller: Yong Liu (Selected Recent Publications); Arizona Eller: Mrinal Ghosh (Selected Recent Publications); Arizona Eller: Nooshin Warren (Publications / Working Papers) |
| 관련 전문분야 | Purdue 8명: Area(s) of Expertise. Research Interests와 원문 라벨을 구분해야 함. |

## 대학별 원래 미추출 인원 및 판정

숫자는 보완 전 미추출 인원이다. 학력은 별도 영역과 소개 속 학위 근거를 합쳐 계산했다. 판정 내용에 있는 확정 누락도 포함한다.

| 대학 | 확보 HTML | About | 학력 | 관심분야 | 연구물 | 확인 내용 |
|---|---:|---:|---:|---:|---:|---|
| Chicago Booth | 10 | 0 | 1 | 6 | 6 | 독립 관심분야/논문 목록은 교수별 차이. 개인 사이트·CV 링크와 구분. |
| UPenn Wharton | 18 | 0 | 1 | 18 | 0 | 18명 모두 독립 Research Interests 항목 미추출. Overview의 연구 설명 및 Research 연구물과 구분. |
| Northwestern Kellogg | 12 | 0 | 0 | 4 | 12 | 12명 Research 패널이 저장 HTML에서 비어 있음. 본문만으로 사이트 전체 미제공 또는 동적 로딩 여부 확정 불가. |
| Stanford GSB | 9 | 2 | 0 | 3 | 1 | 2명 Research Statement를 소개로 못 잡음. 독립 Research Interests와는 별도 라벨. |
| MIT Sloan | 8 | 0 | 0 | 8 | 0 | 독립 Research Interests 대신 소개에 연구 방향 설명. Academic Groups/Area는 별도 항목. |
| Yale SOM | 7 | 0 | 1 | 0 | 1 | 학력·연구물은 교수별 일부 미확인. |
| Duke Fuqua | 7 | 0 | 0 | 1 | 7 | 7명 모두 개별 연구물 목록 미추출. 확인한 페이지는 소개·관심분야 및 CV/개인 사이트 중심. |
| NYU Stern | 10 | 0 | 0 | 1 | 8 | 8명 연구물 미추출. 예: Eva Ascarza는 개인 사이트 링크 제공. |
| Berkeley Haas | 6 | 0 | 0 | 0 | 0 | 네 항목 모두 기존 추출 결과에 있음. |
| UCLA Anderson | 5 | 0 | 0 | 5 | 2 | Tai Lam의 Research 탭, Robert Zeithammer의 대문자 publication 라벨을 추출기가 놓침. 소개 속 연구 방향과 독립 관심분야는 구분. |
| Cornell Johnson | 8 | 1 | 0 | 0 | 8 | 8명 연구물 목록 미추출. 확인한 프로필에는 CV/개인 사이트 링크 제공. Omid Rafieian은 학력·Expertise 중심이며 소개 미확인. |
| Rochester Simon | 10 | 2 | 5 | 0 | 0 | Kristina Brecko/Ali Goli는 소개 대신 관심분야·연구물 중심. 학력은 일부 미확인. |
| Washington Foster | 9 | 9 | 0 | 0 | 1 | 9명 모두 별도 소개 미확인. Education/Expertise/Current Research/Selected Publications 중심. |
| UNC Kenan-Flagler | 13 | 0 | 0 | 0 | 13 | 13명 개별 연구물 목록 미추출. News & Research는 개별 논문 목록과 구분. CV 링크 등 별도 자료 있음. |
| USC Marshall | 10 | 1 | 6 | 0 | 2 | Yanhao Wei 소개와 학력, Guangying Chen 학력을 놓침. 이름/문단 조건이 원인. |
| WashU Olin | 10 | 6 | 4 | 2 | 2 | 1인칭 소개 3명과 Yingkang Xie 학력을 놓침. Baojun Jiang 등은 구조화된 학력·전문분야·연구물 중심. |
| Maryland Smith | 12 | 0 | 3 | 11 | 7 | Jason Choi 헤더 학력 및 Roland Rust 학력 근거를 놓침. 다수 독립 관심분야 없음; 소개의 연구 설명과 구분. |
| Purdue Daniels | 10 | 2 | 2 | 10 | 6 | Area(s) of Expertise 8명을 놓침. Research Interests로 자동 재명명하면 안 됨. 교수별 소개·연구물 제공 차이. |
| UCSD Rady | 4 | 0 | 1 | 1 | 3 | 일부는 소개·Research Areas 및 CV/개인 사이트 중심. |
| Penn State Smeal | 13 | 0 | 0 | 4 | 2 | 교수별 관심분야·연구물 입력 차이. 본문에서 미확인인 항목은 미제공으로 확정하지 않음. |
| Florida Warrington | 6 | 1 | 0 | 0 | 1 | Woochoel Shin은 구조화된 연락처·전문분야·학력 중심, 소개 미확인. |
| Ohio State Fisher | 6 | 1 | 1 | 2 | 4 | Mingyung Kim은 직급·연락처·개인 사이트·강의 중심. 해당 HTML에서 소개·학력 미확인. |
| Texas A&M Mays | 15 | 0 | 0 | 0 | 7 | 7명 연구물 목록 미추출. 다른 교수는 details 형태 연구물 제공하므로 대학 전체 미제공으로 볼 수 없음. |
| Illinois Gies | 4 | 3 | 0 | 0 | 0 | 3명 소개 미확인. Nathan Yang은 학력·경력·연구물·관심분야 중심. |
| Indiana Kelley | 13 | 6 | 3 | 5 | 5 | 6명 소개 미확인, 일부는 학력·전문분야 중심. 별도 3명 404는 제공 여부 판단 불가. |
| Arizona Eller | 5 | 0 | 0 | 1 | 4 | strong 태그의 비표준 publication 라벨을 최소 3명 놓침. |
| Boston Questrom | 8 | 2 | 2 | 8 | 0 | 2명 소개/학력 미확인. 8명 독립 Research Interests 미추출; 나머지 소개 문장의 연구 설명과 구분. |

## 교수별 보완 목록

`미확인`은 이 HTML에서 확인되지 않았다는 뜻이며, 사이트 전체 미제공을 확정하지 않는다.

| 대학 | 교수 | 항목 | 판정 |
|---|---|---|---|
| Chicago Booth | [Andreas Kraft](https://www.chicagobooth.edu/faculty/directory/k/andreas-kraft) | 관심분야 | 저장 HTML에서 미확인 |
| Chicago Booth | [Andreas Kraft](https://www.chicagobooth.edu/faculty/directory/k/andreas-kraft) | 연구물 | 저장 HTML에서 미확인 |
| Chicago Booth | [Avner Strulov-Shlain](https://www.chicagobooth.edu/faculty/directory/s/avner-strulov-shlain) | 관심분야 | 저장 HTML에서 미확인 |
| Chicago Booth | [Avner Strulov-Shlain](https://www.chicagobooth.edu/faculty/directory/s/avner-strulov-shlain) | 연구물 | 저장 HTML에서 미확인 |
| Chicago Booth | [Bradley Shapiro](https://www.chicagobooth.edu/faculty/directory/s/bradley-shapiro) | 관심분야 | 저장 HTML에서 미확인 |
| Chicago Booth | [Bradley Shapiro](https://www.chicagobooth.edu/faculty/directory/s/bradley-shapiro) | 연구물 | 저장 HTML에서 미확인 |
| Chicago Booth | [Giovanni Compiani](https://www.chicagobooth.edu/faculty/directory/c/giovanni-compiani) | 관심분야 | 저장 HTML에서 미확인 |
| Chicago Booth | [Giovanni Compiani](https://www.chicagobooth.edu/faculty/directory/c/giovanni-compiani) | 연구물 | 저장 HTML에서 미확인 |
| Chicago Booth | [Sanjog Misra](https://www.chicagobooth.edu/faculty/directory/m/sanjog-misra) | 학력 | 저장 HTML에서 미확인 |
| Chicago Booth | [Sanjog Misra](https://www.chicagobooth.edu/faculty/directory/m/sanjog-misra) | 관심분야 | 저장 HTML에서 미확인 |
| Chicago Booth | [Sanjog Misra](https://www.chicagobooth.edu/faculty/directory/m/sanjog-misra) | 연구물 | 저장 HTML에서 미확인 |
| Chicago Booth | [Thomas Wiemann](https://www.chicagobooth.edu/faculty/directory/w/thomas-wiemann) | 관심분야 | 저장 HTML에서 미확인 |
| Chicago Booth | [Thomas Wiemann](https://www.chicagobooth.edu/faculty/directory/w/thomas-wiemann) | 연구물 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Aviv Nevo](https://marketing.wharton.upenn.edu/profile/anevo) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Christophe Van den Bulte](https://marketing.wharton.upenn.edu/profile/vdbulte) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [David Reibstein](https://marketing.wharton.upenn.edu/profile/reibstei) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Eric Bradlow](https://marketing.wharton.upenn.edu/profile/ebradlow) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Gerard Cachon](https://marketing.wharton.upenn.edu/profile/cachon) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Jagmohan Raju](https://marketing.wharton.upenn.edu/profile/rajuj) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Kartik Hosanagar](https://marketing.wharton.upenn.edu/profile/kartikh) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Peter Fader](https://marketing.wharton.upenn.edu/profile/faderp) | 학력 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Peter Fader](https://marketing.wharton.upenn.edu/profile/faderp) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Pinar Yildirim](https://marketing.wharton.upenn.edu/profile/pyild) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Raghuram Iyengar](https://marketing.wharton.upenn.edu/profile/riyengar) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Ron Berman](https://marketing.wharton.upenn.edu/profile/ronber) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Ryan Dew](https://marketing.wharton.upenn.edu/profile/ryandew) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Santiago Gallino](https://marketing.wharton.upenn.edu/profile/sgallino) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Thomas S. Robertson](https://marketing.wharton.upenn.edu/profile/trobe) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Ulrich Doraszelski](https://marketing.wharton.upenn.edu/profile/ulrichd) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Walter Zhang](https://marketing.wharton.upenn.edu/profile/wwz) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Z John Zhang](https://marketing.wharton.upenn.edu/profile/zjzhang) | 관심분야 | 저장 HTML에서 미확인 |
| UPenn Wharton | [Zhenling Jiang](https://marketing.wharton.upenn.edu/profile/zhenling) | 관심분야 | 저장 HTML에서 미확인 |
| Northwestern Kellogg | [Anna Tuchman](https://www.kellogg.northwestern.edu/academics-research/faculty/tuchman_anna/) | 연구물 | Research 패널 비어 있음 / 렌더링 후 제공 여부 미확인 |
| Northwestern Kellogg | [Artem Timoshenko](https://www.kellogg.northwestern.edu/academics-research/faculty/timoshenko_artem/) | 연구물 | Research 패널 비어 있음 / 렌더링 후 제공 여부 미확인 |
| Northwestern Kellogg | [Blake McShane](https://www.kellogg.northwestern.edu/academics-research/faculty/mcshane_blake) | 연구물 | Research 패널 비어 있음 / 렌더링 후 제공 여부 미확인 |
| Northwestern Kellogg | [Caio Waisman](https://www.kellogg.northwestern.edu/academics-research/faculty/waisman_caio) | 연구물 | Research 패널 비어 있음 / 렌더링 후 제공 여부 미확인 |
| Northwestern Kellogg | [Eric Anderson](https://www.kellogg.northwestern.edu/academics-research/faculty/anderson_eric_t/) | 연구물 | Research 패널 비어 있음 / 렌더링 후 제공 여부 미확인 |
| Northwestern Kellogg | [Florian Zettelmeyer](https://www.kellogg.northwestern.edu/academics-research/faculty/zettelmeyer_florian/) | 연구물 | Research 패널 비어 있음 / 렌더링 후 제공 여부 미확인 |
| Northwestern Kellogg | [Gregory Carpenter](https://www.kellogg.northwestern.edu/academics-research/faculty/carpenter_gregory/) | 연구물 | Research 패널 비어 있음 / 렌더링 후 제공 여부 미확인 |
| Northwestern Kellogg | [Guy Aridor](https://www.kellogg.northwestern.edu/academics-research/faculty/aridor_guy/) | 관심분야 | 저장 HTML에서 미확인 |
| Northwestern Kellogg | [Guy Aridor](https://www.kellogg.northwestern.edu/academics-research/faculty/aridor_guy/) | 연구물 | Research 패널 비어 있음 / 렌더링 후 제공 여부 미확인 |
| Northwestern Kellogg | [Ilya Morozov](https://www.kellogg.northwestern.edu/academics-research/faculty/morozov_ilya) | 관심분야 | 저장 HTML에서 미확인 |
| Northwestern Kellogg | [Ilya Morozov](https://www.kellogg.northwestern.edu/academics-research/faculty/morozov_ilya) | 연구물 | Research 패널 비어 있음 / 렌더링 후 제공 여부 미확인 |
| Northwestern Kellogg | [Lakshman Krishnamurthi](https://www.kellogg.northwestern.edu/academics-research/faculty/krishnamurthi_lakshman/) | 연구물 | Research 패널 비어 있음 / 렌더링 후 제공 여부 미확인 |
| Northwestern Kellogg | [Nils Wernerfelt](https://www.kellogg.northwestern.edu/academics-research/faculty/wernerfelt_nils/) | 관심분야 | 저장 HTML에서 미확인 |
| Northwestern Kellogg | [Nils Wernerfelt](https://www.kellogg.northwestern.edu/academics-research/faculty/wernerfelt_nils/) | 연구물 | Research 패널 비어 있음 / 렌더링 후 제공 여부 미확인 |
| Northwestern Kellogg | [Ulf Bockenholt](https://www.kellogg.northwestern.edu/academics-research/faculty/bockenholt_ulf/) | 관심분야 | 저장 HTML에서 미확인 |
| Northwestern Kellogg | [Ulf Bockenholt](https://www.kellogg.northwestern.edu/academics-research/faculty/bockenholt_ulf/) | 연구물 | Research 패널 비어 있음 / 렌더링 후 제공 여부 미확인 |
| Stanford GSB | [Kwabena Donkor](https://www.gsb.stanford.edu/faculty-research/faculty/kwabena-baah-donkor) | About | 원문 존재 / 추출 누락 |
| Stanford GSB | [Malika Korganbekova](https://www.gsb.stanford.edu/faculty-research/faculty/malika-korganbekova) | 연구물 | 저장 HTML에서 미확인 |
| Stanford GSB | [Navdeep Sahni](https://www.gsb.stanford.edu/faculty-research/faculty/navdeep-s-sahni) | 관심분야 | 저장 HTML에서 미확인 |
| Stanford GSB | [Sridhar Narayanan](https://www.gsb.stanford.edu/faculty-research/faculty/sridhar-narayanan) | 관심분야 | 저장 HTML에서 미확인 |
| Stanford GSB | [Wesley Hartmann](https://www.gsb.stanford.edu/faculty-research/faculty/wesley-hartmann) | About | 원문 존재 / 추출 누락 |
| Stanford GSB | [Wesley Hartmann](https://www.gsb.stanford.edu/faculty-research/faculty/wesley-hartmann) | 관심분야 | 저장 HTML에서 미확인 |
| MIT Sloan | [Anya Shchetkina](https://mitsloan.mit.edu/faculty/directory/anya-shchetkina) | 관심분야 | 저장 HTML에서 미확인 |
| MIT Sloan | [Catherine Tucker](https://mitsloan.mit.edu/faculty/directory/catherine-tucker) | 관심분야 | 저장 HTML에서 미확인 |
| MIT Sloan | [Dean Eckles](https://mitsloan.mit.edu/faculty/directory/dean-eckles) | 관심분야 | 저장 HTML에서 미확인 |
| MIT Sloan | [Duncan Simester](https://mitsloan.mit.edu/faculty/directory/duncan-simester) | 관심분야 | 저장 HTML에서 미확인 |
| MIT Sloan | [John Hauser](https://mitsloan.mit.edu/faculty/directory/john-r-hauser) | 관심분야 | 저장 HTML에서 미확인 |
| MIT Sloan | [Juanjuan Zhang](https://mitsloan.mit.edu/faculty/directory/juanjuan-zhang) | 관심분야 | 저장 HTML에서 미확인 |
| MIT Sloan | [Ruru Hoong](https://mitsloan.mit.edu/faculty/directory/ruru-hoong) | 관심분야 | 저장 HTML에서 미확인 |
| MIT Sloan | [Sinan Aral](https://mitsloan.mit.edu/faculty/directory/sinan-aral) | 관심분야 | 저장 HTML에서 미확인 |
| Yale SOM | [Soheil Ghili](https://som.yale.edu/faculty-research/faculty-directory/soheil-ghili) | 학력 | 저장 HTML에서 미확인 |
| Yale SOM | [Tong Wang](https://som.yale.edu/faculty-research/faculty-directory/tong-wang) | 연구물 | 저장 HTML에서 미확인 |
| Duke Fuqua | [Bill Boulding](https://www.fuqua.duke.edu/faculty/william-boulding) | 연구물 | 저장 HTML에서 미확인 |
| Duke Fuqua | [Christine Moorman](https://www.fuqua.duke.edu/faculty/christine-moorman) | 연구물 | 저장 HTML에서 미확인 |
| Duke Fuqua | [Devavrat Purohit](https://www.fuqua.duke.edu/faculty/devavrat-debu-purohit) | 연구물 | 저장 HTML에서 미확인 |
| Duke Fuqua | [Preyas Desai](https://www.fuqua.duke.edu/faculty/preyas-desai) | 연구물 | 저장 HTML에서 미확인 |
| Duke Fuqua | [Srinivas Tunuguntla](https://www.fuqua.duke.edu/faculty/srinivas-tunuguntla) | 관심분야 | 저장 HTML에서 미확인 |
| Duke Fuqua | [Srinivas Tunuguntla](https://www.fuqua.duke.edu/faculty/srinivas-tunuguntla) | 연구물 | 저장 HTML에서 미확인 |
| Duke Fuqua | [Tong Guo](https://www.fuqua.duke.edu/faculty/tong-guo) | 연구물 | 저장 HTML에서 미확인 |
| Duke Fuqua | [Wilfred Amaldoss](https://www.fuqua.duke.edu/faculty/wilfred-amaldoss) | 연구물 | 저장 HTML에서 미확인 |
| NYU Stern | [Eva Ascarza](https://www.stern.nyu.edu/faculty/bio/eva-ascarza) | 연구물 | 저장 HTML에서 미확인 |
| NYU Stern | [Jiarui Liu](https://www.stern.nyu.edu/faculty/bio/jiarui-liu) | 연구물 | 저장 HTML에서 미확인 |
| NYU Stern | [Masakazu Ishihara](https://www.stern.nyu.edu/faculty/bio/masakazu-ishihara) | 연구물 | 저장 HTML에서 미확인 |
| NYU Stern | [Qiaochu Wang](https://www.stern.nyu.edu/faculty/bio/Qiaochu-Wang) | 연구물 | 저장 HTML에서 미확인 |
| NYU Stern | [Raluca Ursu](http://www.stern.nyu.edu/faculty/bio/raluca-ursu) | 연구물 | 저장 HTML에서 미확인 |
| NYU Stern | [Runshan Fu](https://www.stern.nyu.edu/faculty/bio/runshan-fu) | 연구물 | 저장 HTML에서 미확인 |
| NYU Stern | [Vishal Singh](https://www.stern.nyu.edu/faculty/bio/vishal-singh) | 관심분야 | 저장 HTML에서 미확인 |
| NYU Stern | [Vishal Singh](https://www.stern.nyu.edu/faculty/bio/vishal-singh) | 연구물 | 저장 HTML에서 미확인 |
| NYU Stern | [Xiao Liu](http://www.stern.nyu.edu/faculty/bio/xiao-liu) | 연구물 | 저장 HTML에서 미확인 |
| UCLA Anderson | [Anand Bodapati](https://www.anderson.ucla.edu/faculty-and-research/marketing/faculty/bodapati) | 관심분야 | 저장 HTML에서 미확인 |
| UCLA Anderson | [Brett Hollenbeck](https://www.anderson.ucla.edu/faculty-and-research/marketing/faculty/hollenbeck) | 관심분야 | 저장 HTML에서 미확인 |
| UCLA Anderson | [Elisabeth Honka](https://www.anderson.ucla.edu/faculty-and-research/marketing/faculty/honka) | 관심분야 | 저장 HTML에서 미확인 |
| UCLA Anderson | [Robert Zeithammer](https://www.anderson.ucla.edu/faculty-and-research/marketing/faculty/zeithammer) | 관심분야 | 저장 HTML에서 미확인 |
| UCLA Anderson | [Robert Zeithammer](https://www.anderson.ucla.edu/faculty-and-research/marketing/faculty/zeithammer) | 연구물 | 원문 존재 / 추출 누락 |
| UCLA Anderson | [Tai Lam](https://www.anderson.ucla.edu/faculty-and-research/marketing/faculty/lam) | 관심분야 | 저장 HTML에서 미확인 |
| UCLA Anderson | [Tai Lam](https://www.anderson.ucla.edu/faculty-and-research/marketing/faculty/lam) | 연구물 | 원문 존재 / 추출 누락 |
| Cornell Johnson | [Emaad Manzoor](https://business.cornell.edu/profiles/eam398/) | 연구물 | 저장 HTML에서 미확인 |
| Cornell Johnson | [Khaled Boughanmi](https://business.cornell.edu/profiles/kb746) | 연구물 | 저장 HTML에서 미확인 |
| Cornell Johnson | [Omid Rafieian](https://business.cornell.edu/profiles/or83/) | About | 저장 HTML에서 미확인 |
| Cornell Johnson | [Omid Rafieian](https://business.cornell.edu/profiles/or83/) | 연구물 | 저장 HTML에서 미확인 |
| Cornell Johnson | [Sachin Gupta](https://business.cornell.edu/profiles/sg248/) | 연구물 | 저장 HTML에서 미확인 |
| Cornell Johnson | [Shreya Kankanhalli](https://business.cornell.edu/profiles/sak355/) | 연구물 | 저장 HTML에서 미확인 |
| Cornell Johnson | [Tommaso Bondi](https://business.cornell.edu/profiles/tb558) | 연구물 | 저장 HTML에서 미확인 |
| Cornell Johnson | [Vrinda Kadiyali](https://business.cornell.edu/profiles/vk24/) | 연구물 | 저장 HTML에서 미확인 |
| Cornell Johnson | [Young Hoon Park](https://business.cornell.edu/profiles/yp34/) | 연구물 | 저장 HTML에서 미확인 |
| Rochester Simon | [Ali Goli](https://simon.rochester.edu/faculty/ali-goli) | About | 저장 HTML에서 미확인 |
| Rochester Simon | [Ali Goli](https://simon.rochester.edu/faculty/ali-goli) | 학력 | 저장 HTML에서 미확인 |
| Rochester Simon | [Greg Shaffer](https://simon.rochester.edu/faculty/greg-shaffer) | 학력 | 저장 HTML에서 미확인 |
| Rochester Simon | [Hana Choi](https://simon.rochester.edu/faculty/hana-choi) | 학력 | 저장 HTML에서 미확인 |
| Rochester Simon | [Kristina Brecko](https://simon.rochester.edu/faculty/kristina-brecko) | About | 저장 HTML에서 미확인 |
| Rochester Simon | [Kristina Brecko](https://simon.rochester.edu/faculty/kristina-brecko) | 학력 | 저장 HTML에서 미확인 |
| Rochester Simon | [Paul Ellickson](https://simon.rochester.edu/faculty/paul-ellickson) | 학력 | 저장 HTML에서 미확인 |
| Washington Foster | [Amin Sayedi](https://foster.uw.edu/faculty-research/directory/amin-sayedi) | About | 저장 HTML에서 미확인 |
| Washington Foster | [Hema Yoganarasimhan](https://foster.uw.edu/faculty-research/directory/hema-yoganarasimhan) | About | 저장 HTML에서 미확인 |
| Washington Foster | [Jeffrey Shulman](https://foster.uw.edu/faculty-research/directory/jeffrey-shulman) | About | 저장 HTML에서 미확인 |
| Washington Foster | [Natalie Mizik](https://foster.uw.edu/faculty-research/directory/natalie-mizik) | About | 저장 HTML에서 미확인 |
| Washington Foster | [Oliver Rutz](https://foster.uw.edu/faculty-research/directory/oliver-rutz) | About | 저장 HTML에서 미확인 |
| Washington Foster | [Reza Roshangarzadeh](https://foster.uw.edu/faculty-research/directory/reza-roshangarzadeh) | About | 저장 HTML에서 미확인 |
| Washington Foster | [Reza Roshangarzadeh](https://foster.uw.edu/faculty-research/directory/reza-roshangarzadeh) | 연구물 | 저장 HTML에서 미확인 |
| Washington Foster | [Robert W. Palmatier](https://foster.uw.edu/faculty-research/directory/robert-palmatier) | About | 저장 HTML에서 미확인 |
| Washington Foster | [Shirsho Biswas](https://foster.uw.edu/faculty-research/directory/shirsho-biswas) | About | 저장 HTML에서 미확인 |
| Washington Foster | [Zikun Ye](https://foster.uw.edu/faculty-research/directory/zikun-ye) | About | 저장 HTML에서 미확인 |
| UNC Kenan-Flagler | [Barry Bayus](https://www.kenan-flagler.unc.edu/faculty/directory/barry-bayus) | 연구물 | 저장 HTML에서 미확인 |
| UNC Kenan-Flagler | [Eddie Ning](https://www.kenan-flagler.unc.edu/faculty/directory/z-eddie-ning) | 연구물 | 저장 HTML에서 미확인 |
| UNC Kenan-Flagler | [Fei Long](https://www.kenan-flagler.unc.edu/faculty/directory/fei-long) | 연구물 | 저장 HTML에서 미확인 |
| UNC Kenan-Flagler | [Ingrid Koch](https://www.kenan-flagler.unc.edu/faculty/directory/ingrid-koch) | 연구물 | 저장 HTML에서 미확인 |
| UNC Kenan-Flagler | [Jan-Benedict Steenkamp](https://www.kenan-flagler.unc.edu/faculty/directory/jan-benedict-steenkamp) | 연구물 | 저장 HTML에서 미확인 |
| UNC Kenan-Flagler | [Kristopher Keller](https://www.kenan-flagler.unc.edu/faculty/directory/kristopher-keller) | 연구물 | 저장 HTML에서 미확인 |
| UNC Kenan-Flagler | [Longxiu Tian](https://www.kenan-flagler.unc.edu/faculty/directory/longxiu-tian) | 연구물 | 저장 HTML에서 미확인 |
| UNC Kenan-Flagler | [Navid Mojir](https://www.kenan-flagler.unc.edu/faculty/directory/navid-mojir) | 연구물 | 저장 HTML에서 미확인 |
| UNC Kenan-Flagler | [Norris Bruce](https://www.kenan-flagler.unc.edu/faculty/directory/norris-bruce) | 연구물 | 저장 HTML에서 미확인 |
| UNC Kenan-Flagler | [Rajdeep Grewal](https://www.kenan-flagler.unc.edu/faculty/directory/rajdeep-grewal) | 연구물 | 저장 HTML에서 미확인 |
| UNC Kenan-Flagler | [Sibel Sozuer](https://www.kenan-flagler.unc.edu/faculty/directory/sibel-sozuer) | 연구물 | 저장 HTML에서 미확인 |
| UNC Kenan-Flagler | [Sridhar Balasubramanian](https://www.kenan-flagler.unc.edu/faculty/directory/sridhar-balasubramanian) | 연구물 | 저장 HTML에서 미확인 |
| UNC Kenan-Flagler | [Sriram Venkataraman](https://www.kenan-flagler.unc.edu/faculty/directory/sriram-venkataraman) | 연구물 | 저장 HTML에서 미확인 |
| USC Marshall | [Anthony Dukes](https://www.marshall.usc.edu/personnel/anthony-dukes) | 학력 | 저장 HTML에서 미확인 |
| USC Marshall | [Guangying Chen](https://www.marshall.usc.edu/personnel/guangying-chen) | 학력 | 원문 존재 / 추출 누락 |
| USC Marshall | [Guangying Chen](https://www.marshall.usc.edu/personnel/guangying-chen) | 연구물 | 저장 HTML에서 미확인 |
| USC Marshall | [Sha Yang](https://www.marshall.usc.edu/personnel/sha-yang) | 학력 | 저장 HTML에서 미확인 |
| USC Marshall | [Shantanu Dutta](https://www.marshall.usc.edu/personnel/shantanu-dutta) | 학력 | 저장 HTML에서 미확인 |
| USC Marshall | [Sivaramakrishnan Siddarth](https://www.marshall.usc.edu/personnel/sivaramakrishnan-siddarth) | 학력 | 저장 HTML에서 미확인 |
| USC Marshall | [Yanhao Wei](https://www.marshall.usc.edu/personnel/yanhao-max-wei) | About | 원문 존재 / 추출 누락 |
| USC Marshall | [Yanhao Wei](https://www.marshall.usc.edu/personnel/yanhao-max-wei) | 학력 | 원문 존재 / 추출 누락 |
| USC Marshall | [Yunhao Huang](https://www.marshall.usc.edu/personnel/yunhao-huang) | 연구물 | 저장 HTML에서 미확인 |
| WashU Olin | [Baojun Jiang](https://olin.washu.edu/faculty/baojun-jiang) | About | 저장 HTML에서 미확인 |
| WashU Olin | [Meng Liu](https://olin.washu.edu/faculty/meng-liu) | About | 원문 존재 / 추출 누락 |
| WashU Olin | [Meng Liu](https://olin.washu.edu/faculty/meng-liu) | 학력 | 저장 HTML에서 미확인 |
| WashU Olin | [Meng Liu](https://olin.washu.edu/faculty/meng-liu) | 관심분야 | 저장 HTML에서 미확인 |
| WashU Olin | [Raphael Thomadsen](https://olin.washu.edu/faculty/raphael-thomadsen) | About | 저장 HTML에서 미확인 |
| WashU Olin | [Xiang Hui](https://olin.washu.edu/faculty/xiang-hui) | About | 원문 존재 / 추출 누락 |
| WashU Olin | [Xiang Hui](https://olin.washu.edu/faculty/xiang-hui) | 학력 | 저장 HTML에서 미확인 |
| WashU Olin | [Xiang Hui](https://olin.washu.edu/faculty/xiang-hui) | 연구물 | 저장 HTML에서 미확인 |
| WashU Olin | [Yingkang Xie](https://olin.washu.edu/faculty/yingkang-xie) | About | 원문 존재 / 추출 누락 |
| WashU Olin | [Yingkang Xie](https://olin.washu.edu/faculty/yingkang-xie) | 학력 | 원문 존재 / 추출 누락 |
| WashU Olin | [Zijun Tian](https://olin.washu.edu/faculty/zijun-tian) | About | 저장 HTML에서 미확인 |
| WashU Olin | [Zijun Tian](https://olin.washu.edu/faculty/zijun-tian) | 학력 | 저장 HTML에서 미확인 |
| WashU Olin | [Zijun Tian](https://olin.washu.edu/faculty/zijun-tian) | 관심분야 | 저장 HTML에서 미확인 |
| WashU Olin | [Zijun Tian](https://olin.washu.edu/faculty/zijun-tian) | 연구물 | 저장 HTML에서 미확인 |
| Maryland Smith | [Bobby Zhou](https://www.rhsmith.umd.edu/directory/bo-bobby-zhou) | 관심분야 | 저장 HTML에서 미확인 |
| Maryland Smith | [Bobby Zhou](https://www.rhsmith.umd.edu/directory/bo-bobby-zhou) | 연구물 | 저장 HTML에서 미확인 |
| Maryland Smith | [Daniel McCarthy](https://www.rhsmith.umd.edu/directory/daniel-mccarthy) | 관심분야 | 저장 HTML에서 미확인 |
| Maryland Smith | [Daniel McCarthy](https://www.rhsmith.umd.edu/directory/daniel-mccarthy) | 연구물 | 저장 HTML에서 미확인 |
| Maryland Smith | [Jason Choi](https://www.rhsmith.umd.edu/directory/w-jason-choi) | 학력 | 원문 존재 / 추출 누락 |
| Maryland Smith | [Jason Choi](https://www.rhsmith.umd.edu/directory/w-jason-choi) | 관심분야 | 저장 HTML에서 미확인 |
| Maryland Smith | [Jason Choi](https://www.rhsmith.umd.edu/directory/w-jason-choi) | 연구물 | 저장 HTML에서 미확인 |
| Maryland Smith | [Jie Zhang](https://www.rhsmith.umd.edu/directory/jie-zhang) | 관심분야 | 저장 HTML에서 미확인 |
| Maryland Smith | [Liye Ma](https://www.rhsmith.umd.edu/directory/liye-ma) | 관심분야 | 저장 HTML에서 미확인 |
| Maryland Smith | [Liye Ma](https://www.rhsmith.umd.edu/directory/liye-ma) | 연구물 | 저장 HTML에서 미확인 |
| Maryland Smith | [Michael Trusov](https://www.rhsmith.umd.edu/directory/michael-trusov) | 관심분야 | 저장 HTML에서 미확인 |
| Maryland Smith | [Michel Wedel](https://www.rhsmith.umd.edu/directory/michel-wedel) | 관심분야 | 저장 HTML에서 미확인 |
| Maryland Smith | [P K Kannan](https://www.rhsmith.umd.edu/directory/p-k-kannan) | 학력 | 저장 HTML에서 미확인 |
| Maryland Smith | [P K Kannan](https://www.rhsmith.umd.edu/directory/p-k-kannan) | 관심분야 | 저장 HTML에서 미확인 |
| Maryland Smith | [P K Kannan](https://www.rhsmith.umd.edu/directory/p-k-kannan) | 연구물 | 저장 HTML에서 미확인 |
| Maryland Smith | [Roland Rust](https://www.rhsmith.umd.edu/directory/roland-rust) | 학력 | 원문 존재 / 추출 누락 |
| Maryland Smith | [Roland Rust](https://www.rhsmith.umd.edu/directory/roland-rust) | 관심분야 | 저장 HTML에서 미확인 |
| Maryland Smith | [Wendy Moe](https://www.rhsmith.umd.edu/directory/wendy-w-moe) | 관심분야 | 저장 HTML에서 미확인 |
| Maryland Smith | [Xinying Hao](https://www.rhsmith.umd.edu/directory/xinying-hao) | 관심분야 | 저장 HTML에서 미확인 |
| Maryland Smith | [Xinying Hao](https://www.rhsmith.umd.edu/directory/xinying-hao) | 연구물 | 저장 HTML에서 미확인 |
| Maryland Smith | [Yogesh Joshi](https://www.rhsmith.umd.edu/directory/yogesh-joshi) | 연구물 | 저장 HTML에서 미확인 |
| Purdue Daniels | [Ankit Sisodia](https://business.purdue.edu/directory/bio.php?username=asisodia) | 관심분야 | 관련 Expertise 원문 존재 / 라벨 매핑 누락 |
| Purdue Daniels | [Ankit Sisodia](https://business.purdue.edu/directory/bio.php?username=asisodia) | 연구물 | 저장 HTML에서 미확인 |
| Purdue Daniels | [Daisy Dai](https://business.purdue.edu/directory/bio.php?username=dai196) | 관심분야 | 관련 Expertise 원문 존재 / 라벨 매핑 누락 |
| Purdue Daniels | [Federico Rossi](https://business.purdue.edu/directory/bio.php?username=rossif) | 학력 | 저장 HTML에서 미확인 |
| Purdue Daniels | [Federico Rossi](https://business.purdue.edu/directory/bio.php?username=rossif) | 관심분야 | 관련 Expertise 원문 존재 / 라벨 매핑 누락 |
| Purdue Daniels | [Federico Rossi](https://business.purdue.edu/directory/bio.php?username=rossif) | 연구물 | 저장 HTML에서 미확인 |
| Purdue Daniels | [Franco Berbeglia](https://business.purdue.edu/directory/bio.php?username=fberbe) | About | 저장 HTML에서 미확인 |
| Purdue Daniels | [Franco Berbeglia](https://business.purdue.edu/directory/bio.php?username=fberbe) | 관심분야 | 관련 Expertise 원문 존재 / 라벨 매핑 누락 |
| Purdue Daniels | [Franco Berbeglia](https://business.purdue.edu/directory/bio.php?username=fberbe) | 연구물 | 저장 HTML에서 미확인 |
| Purdue Daniels | [Guofang Huang](https://business.purdue.edu/directory/bio.php?username=huan1259) | 관심분야 | 관련 Expertise 원문 존재 / 라벨 매핑 누락 |
| Purdue Daniels | [Jason Yujian Zhao](https://business.purdue.edu/directory/bio.php?username=jyzhao) | About | 저장 HTML에서 미확인 |
| Purdue Daniels | [Jason Yujian Zhao](https://business.purdue.edu/directory/bio.php?username=jyzhao) | 관심분야 | 저장 HTML에서 미확인 |
| Purdue Daniels | [Jason Yujian Zhao](https://business.purdue.edu/directory/bio.php?username=jyzhao) | 연구물 | 저장 HTML에서 미확인 |
| Purdue Daniels | [Qiang Liu](https://business.purdue.edu/directory/bio.php?username=liu6) | 관심분야 | 관련 Expertise 원문 존재 / 라벨 매핑 누락 |
| Purdue Daniels | [Ting Zhu](https://business.purdue.edu/directory/bio.php?username=zhu640) | 관심분야 | 관련 Expertise 원문 존재 / 라벨 매핑 누락 |
| Purdue Daniels | [Ting Zhu](https://business.purdue.edu/directory/bio.php?username=zhu640) | 연구물 | 저장 HTML에서 미확인 |
| Purdue Daniels | [Vineet Kumar](https://business.purdue.edu/directory/bio.php?username=kuma1117) | 학력 | 저장 HTML에서 미확인 |
| Purdue Daniels | [Vineet Kumar](https://business.purdue.edu/directory/bio.php?username=kuma1117) | 관심분야 | 저장 HTML에서 미확인 |
| Purdue Daniels | [Vineet Kumar](https://business.purdue.edu/directory/bio.php?username=kuma1117) | 연구물 | 저장 HTML에서 미확인 |
| Purdue Daniels | [Wooyong Jo](https://business.purdue.edu/directory/bio.php?username=jo63) | 관심분야 | 관련 Expertise 원문 존재 / 라벨 매핑 누락 |
| UCSD Rady | [Karsten Hansen](https://rady.ucsd.edu/faculty-research/faculty/karsten-hansen.html) | 연구물 | 저장 HTML에서 미확인 |
| UCSD Rady | [Kenneth Wilbur](https://rady.ucsd.edu/faculty-research/faculty/kenneth-wilbur.html) | 학력 | 저장 HTML에서 미확인 |
| UCSD Rady | [Kenneth Wilbur](https://rady.ucsd.edu/faculty-research/faculty/kenneth-wilbur.html) | 연구물 | 저장 HTML에서 미확인 |
| UCSD Rady | [Richard Faltings](https://rady.ucsd.edu/faculty-research/faculty/richard-faltings.html) | 관심분야 | 저장 HTML에서 미확인 |
| UCSD Rady | [Richard Faltings](https://rady.ucsd.edu/faculty-research/faculty/richard-faltings.html) | 연구물 | 저장 HTML에서 미확인 |
| Penn State Smeal | [Hans Baumgartner](https://smeal.psu.edu/directory/person/jxb14) | 관심분야 | 저장 HTML에서 미확인 |
| Penn State Smeal | [Joseph Jason Bell](https://smeal.psu.edu/directory/person/jjb6945) | 관심분야 | 저장 HTML에서 미확인 |
| Penn State Smeal | [Ning Zhong](https://smeal.psu.edu/directory/person/nuz85) | 관심분야 | 저장 HTML에서 미확인 |
| Penn State Smeal | [Sean Melessa](https://smeal.psu.edu/directory/person/sjm6134) | 관심분야 | 저장 HTML에서 미확인 |
| Penn State Smeal | [Sean Melessa](https://smeal.psu.edu/directory/person/sjm6134) | 연구물 | 저장 HTML에서 미확인 |
| Penn State Smeal | [Wreetabrata Kar](https://smeal.psu.edu/directory/person/wxk5196) | 연구물 | 저장 HTML에서 미확인 |
| Florida Warrington | [Annie Shi](https://warrington.ufl.edu/directory/annie-shi) | 연구물 | 저장 HTML에서 미확인 |
| Florida Warrington | [Woochoel Shin](https://warrington.ufl.edu/directory/woochoel-shin) | About | 저장 HTML에서 미확인 |
| Ohio State Fisher | [Elea Feit](https://fisher.osu.edu/people/feit.19) | 관심분야 | 저장 HTML에서 미확인 |
| Ohio State Fisher | [Elea Feit](https://fisher.osu.edu/people/feit.19) | 연구물 | 저장 HTML에서 미확인 |
| Ohio State Fisher | [Greg Allenby](https://fisher.osu.edu/people/allenby.1) | 연구물 | 저장 HTML에서 미확인 |
| Ohio State Fisher | [Jeff Dotson](https://fisher.osu.edu/people/dotson.83) | 연구물 | 저장 HTML에서 미확인 |
| Ohio State Fisher | [Mingyung Kim](https://fisher.osu.edu/people/kim.9572) | About | 저장 HTML에서 미확인 |
| Ohio State Fisher | [Mingyung Kim](https://fisher.osu.edu/people/kim.9572) | 학력 | 저장 HTML에서 미확인 |
| Ohio State Fisher | [Mingyung Kim](https://fisher.osu.edu/people/kim.9572) | 관심분야 | 저장 HTML에서 미확인 |
| Ohio State Fisher | [Mingyung Kim](https://fisher.osu.edu/people/kim.9572) | 연구물 | 저장 HTML에서 미확인 |
| Texas A&M Mays | [Bingqing Li](https://mays.tamu.edu/directory/bingqing-li) | 연구물 | 저장 HTML에서 미확인 |
| Texas A&M Mays | [Nandini Ramani](https://mays.tamu.edu/directory/nandini-ramani) | 연구물 | 저장 HTML에서 미확인 |
| Texas A&M Mays | [Rahul Suhag](https://mays.tamu.edu/directory/rahul-suhag) | 연구물 | 저장 HTML에서 미확인 |
| Texas A&M Mays | [Rajan Varadarajan](https://mays.tamu.edu/directory/rajan-varadarajan) | 연구물 | 저장 HTML에서 미확인 |
| Texas A&M Mays | [Shrihari Sridhar](https://mays.tamu.edu/directory/shrihari-sridhar) | 연구물 | 저장 HTML에서 미확인 |
| Texas A&M Mays | [Srini Vijayaraghavan](https://mays.tamu.edu/directory/srini-vijayaraghavan) | 연구물 | 저장 HTML에서 미확인 |
| Texas A&M Mays | [Stephen Anderson](https://mays.tamu.edu/directory/stephen-j-anderson) | 연구물 | 저장 HTML에서 미확인 |
| Illinois Gies | [Nathan Yang](https://giesbusiness.illinois.edu/profile/nathan-yang) | About | 저장 HTML에서 미확인 |
| Illinois Gies | [Ying Bao](https://giesbusiness.illinois.edu/profile/ying-bao) | About | 저장 HTML에서 미확인 |
| Illinois Gies | [Yunchuan Liu](https://giesbusiness.illinois.edu/profile/yunchuanfrank-liu) | About | 저장 HTML에서 미확인 |
| Indiana Kelley | [Maximilian Matthe](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=MPMATTHE) | About | 저장 HTML에서 미확인 |
| Indiana Kelley | [Maximilian Matthe](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=MPMATTHE) | 학력 | 저장 HTML에서 미확인 |
| Indiana Kelley | [Maximilian Matthe](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=MPMATTHE) | 관심분야 | 저장 HTML에서 미확인 |
| Indiana Kelley | [Maximilian Matthe](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=MPMATTHE) | 연구물 | 저장 HTML에서 미확인 |
| Indiana Kelley | [Muzeeb Shaik](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=SHAIKMU) | 관심분야 | 저장 HTML에서 미확인 |
| Indiana Kelley | [Muzeeb Shaik](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=SHAIKMU) | 연구물 | 저장 HTML에서 미확인 |
| Indiana Kelley | [Raymond R. Burke](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=RAYBURKE) | About | 저장 HTML에서 미확인 |
| Indiana Kelley | [Roman Welden](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=RWELDEN) | 연구물 | 저장 HTML에서 미확인 |
| Indiana Kelley | [Weiqing Zhang](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=ZHANWEIQ) | About | 저장 HTML에서 미확인 |
| Indiana Kelley | [Weiqing Zhang](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=ZHANWEIQ) | 학력 | 저장 HTML에서 미확인 |
| Indiana Kelley | [Weiqing Zhang](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=ZHANWEIQ) | 관심분야 | 저장 HTML에서 미확인 |
| Indiana Kelley | [Weiqing Zhang](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=ZHANWEIQ) | 연구물 | 저장 HTML에서 미확인 |
| Indiana Kelley | [Xian Gu](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=XIANGU) | About | 저장 HTML에서 미확인 |
| Indiana Kelley | [Xinyao Kong](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=XK2) | About | 저장 HTML에서 미확인 |
| Indiana Kelley | [Xinyao Kong](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=XK2) | 관심분야 | 저장 HTML에서 미확인 |
| Indiana Kelley | [Zekun Liu](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=ZL73) | About | 저장 HTML에서 미확인 |
| Indiana Kelley | [Zekun Liu](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=ZL73) | 학력 | 저장 HTML에서 미확인 |
| Indiana Kelley | [Zekun Liu](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=ZL73) | 관심분야 | 저장 HTML에서 미확인 |
| Indiana Kelley | [Zekun Liu](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=ZL73) | 연구물 | 저장 HTML에서 미확인 |
| Arizona Eller | [Mrinal Ghosh](https://eller.arizona.edu/people/mrinal-ghosh) | 연구물 | 원문 존재 / 추출 누락 |
| Arizona Eller | [Nooshin Warren](https://eller.arizona.edu/people/nooshin-warren) | 연구물 | 원문 존재 / 추출 누락 |
| Arizona Eller | [Yong Liu](https://eller.arizona.edu/people/yong-liu) | 연구물 | 원문 존재 / 추출 누락 |
| Arizona Eller | [Zachary Nolan](https://eller.arizona.edu/person/zachary-nolan) | 관심분야 | 저장 HTML에서 미확인 |
| Arizona Eller | [Zachary Nolan](https://eller.arizona.edu/person/zachary-nolan) | 연구물 | 저장 HTML에서 미확인 |
| Boston Questrom | [Andrey Fradkin](https://www.bu.edu/questrom/profiles/andrey-fradkin) | 관심분야 | 저장 HTML에서 미확인 |
| Boston Questrom | [Garrett Johnson](https://www.bu.edu/questrom/profiles/garrett-johnson) | 관심분야 | 저장 HTML에서 미확인 |
| Boston Questrom | [Georgios Zervas](https://www.bu.edu/questrom/profiles/georgios-zervas) | About | 저장 HTML에서 미확인 |
| Boston Questrom | [Georgios Zervas](https://www.bu.edu/questrom/profiles/georgios-zervas) | 학력 | 저장 HTML에서 미확인 |
| Boston Questrom | [Georgios Zervas](https://www.bu.edu/questrom/profiles/georgios-zervas) | 관심분야 | 저장 HTML에서 미확인 |
| Boston Questrom | [Jonathan Hibbard](https://www.bu.edu/questrom/profiles/jonathan-hibbard) | 관심분야 | 저장 HTML에서 미확인 |
| Boston Questrom | [Monic Sun](https://www.bu.edu/questrom/profiles/monic-sun) | 관심분야 | 저장 HTML에서 미확인 |
| Boston Questrom | [Shuba Srinivasan](https://www.bu.edu/questrom/profiles/shuba-srinivasan) | 관심분야 | 저장 HTML에서 미확인 |
| Boston Questrom | [Shunto Kobayashi](https://www.bu.edu/questrom/profiles/shunto-kobayashi) | About | 저장 HTML에서 미확인 |
| Boston Questrom | [Shunto Kobayashi](https://www.bu.edu/questrom/profiles/shunto-kobayashi) | 학력 | 저장 HTML에서 미확인 |
| Boston Questrom | [Shunto Kobayashi](https://www.bu.edu/questrom/profiles/shunto-kobayashi) | 관심분야 | 저장 HTML에서 미확인 |
| Boston Questrom | [Tesary Lin](https://www.bu.edu/questrom/profiles/tesary-lin) | 관심분야 | 저장 HTML에서 미확인 |
