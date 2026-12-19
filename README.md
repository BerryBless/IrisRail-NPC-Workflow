# 아이리스 벨 · 주인공 모델 하나로 NPC까지 만들기

**주인공의 얼굴과 손짓을 살리면서 삼각형을 얼마나 줄일 수 있을까요?**

아이리스 벨은 막차를 배웅하는 철도 신호수입니다. 가까이서 보면 장갑의 박음질과 허리 사슬의 고리까지 보입니다. 멀리서도 눈에 띄는 건 구릿빛 단발과 제복의 윤곽, 그리고 랜턴을 들어 올리며 짓는 미소입니다. 그 차이를 기준으로 어디에 면을 남길지 정했습니다.

[**39초 타임랩스 받기**](https://github.com/BerryBless/IrisRail-NPC-Workflow/releases/download/v1.0/Iris_Hero_to_NPC.mp4)　·　[**아웃라이너**](아웃라이너.md)　·　[**면을 줄인 과정 29컷**](과정.md)　·　[**부위별 설정화 22장**](설정화.md)　·　[**모델과 제작 자료**](https://github.com/BerryBless/IrisRail-NPC-Workflow/releases/tag/v1.0)

[![주인공과 NPC의 앞뒤, 얼굴, 손과 랜턴 비교](sheets/preview/21_comparison.jpg)](sheets/plates/21_comparison.png)

## 주인공에서 NPC까지 39초

<p align="center"><a href="https://github.com/BerryBless/IrisRail-NPC-Workflow/releases/download/v1.0/Iris_Hero_to_NPC.mp4"><img src="assets/making/Iris_Preview.gif" width="432" alt="주인공의 눈과 옷, 랜턴을 다듬고 면을 줄인 뒤 같은 동작으로 비교하는 39초 영상"></a></p>

미리보기를 누르면 1,080 × 1,350 해상도, 초당 24프레임의 원본 영상을 받을 수 있습니다.

## 달라진 부분과 그대로 둔 부분

| 비교 항목 | 주인공 | NPC |
|---|---:|---:|
| 삼각형 수 · 랜턴 포함 | 871,448 | 46,719 |
| GLB 파일 크기 | 44.0 MB | 11.2 MB |
| 의상 텍스처 한 변 | 4,096 px | 2,048 px |
| GLB 프리미티브 수 | 44 | 5 |
| 본 / 표정 키 | 76 / 16 | 76 / 16 |

삼각형 수를 **94.6%** 줄였습니다. 두 모델에서 4초짜리 동작의 애니메이션 채널 229개를 대조했을 때 키프레임의 시점과 값은 모두 같았습니다. 메시가 달라지면서 팔꿈치와 랜턴 렌즈는 조금 더 각져 보입니다. 게임 엔진에서 프레임 속도나 드로 콜은 측정하지 않았습니다.

[![전신 정면, 왼쪽, 뒷면과 제복 확대](sheets/preview/01_hero_turnaround.jpg)](sheets/plates/01_hero_turnaround.png)

## 모델을 직접 열어 보려면

| 파일 | 들어 있는 것 |
|---|---|
| [게임 모델과 방송용 아바타](https://github.com/BerryBless/IrisRail-NPC-Workflow/releases/download/v1.0/Iris_Models.zip) | 주인공과 NPC의 GLB, 방송용 GLB와 VRM 1.0, 초기 모델과 리깅 원본 |
| [Blender 편집 파일](https://github.com/BerryBless/IrisRail-NPC-Workflow/releases/download/v1.0/Iris_Blender.zip) | 주인공·NPC·방송용 장면 |
| [중간 단계의 Blender 파일](https://github.com/BerryBless/IrisRail-NPC-Workflow/releases/download/v1.0/Iris_Stages.zip) | 뼈대를 붙인 세 장면과 면 수를 줄여 가며 저장한 세 장면 |
| [설정화 PDF](https://github.com/BerryBless/IrisRail-NPC-Workflow/releases/download/v1.0/Iris_Bell_Model_Sheets.pdf) · [PNG와 PDF 묶음](https://github.com/BerryBless/IrisRail-NPC-Workflow/releases/download/v1.0/Iris_Bell_Sheets.zip) | 전신 비례, 표정, 입 모양, 의상, 소품, 관절과 최적화 비교 |
| [투명 배경 촬영 원본](https://github.com/BerryBless/IrisRail-NPC-Workflow/releases/download/v1.0/Iris_Sheet_Renders.zip) | 시트에 사용한 전신과 부위별 사진을 포함한 126장 |

완성된 NPC는 `lod/release/Iris_NPC.glb`입니다. 주인공은 `refine/release/Iris_Hero.glb`, 방송용은 `refine/release/Iris_Bell.vrm`입니다. 이름이 비슷한 실험본과 헷갈리지 않도록 최종 모델을 구분했습니다.

[첫 모델 제작 영상](https://github.com/BerryBless/IrisRail-NPC-Workflow/releases/download/v1.0/Iris_Origins.mp4) · [얼굴과 의상 다듬기](https://github.com/BerryBless/IrisRail-NPC-Workflow/releases/download/v1.0/Iris_Details.mp4) · [8초 회전 영상](https://github.com/BerryBless/IrisRail-NPC-Workflow/releases/download/v1.0/Iris_reel.mp4) · [작업 순서와 실행 방법](아웃라이너.md) · [참고 문헌](참고문헌.md)

## 공개 목적과 이용 범위

개인 비상업 포트폴리오로 제작 과정을 공개합니다. 아이리스는 글로 설정을 작성해 Tripo Studio에서 기본 모델과 초기 리깅을 만든 뒤, Blender에서 얼굴과 손, 옷 장식, 랜턴, 표정과 동작을 작업한 캐릭터입니다. 제작 코드와 문서 작성에 AI 도구를 사용했습니다.

모델의 상업적 이용·재배포나 타인의 방송용 아바타 사용을 일괄 허용하지 않습니다. 적용되는 서비스 약관과 각각의 자료에 이미 부여된 권리는 그대로 유지됩니다. [이용 안내와 출처](이용안내.md)

## 피드백을 기다립니다

[전후 사진](과정.md)을 봤을 때 가장 먼저 눈에 띄는 차이는 어디인가요? NPC에 면을 조금 더 쓸 수 있다면 어느 부분에 쓰고 싶은지도 [이슈](https://github.com/BerryBless/IrisRail-NPC-Workflow/issues)에 남겨 주세요.
