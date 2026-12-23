# 물고기 등록증: 몸 잘림 심사와 물고기 찾는 모델

3일차 개인 과제입니다.

- [`day03.ipynb`](day03.ipynb): 몸이 잘렸는지 심사하는 계산을 CPU와 GPU에서 비교한 제출본
- [`train_fish_result.ipynb`](train_fish_result.ipynb): 사진만 보고 물고기 자리를 칠하는 모델(U-Net)을 40 epoch 학습한 기록. 시험 IoU 0.533
- [`fish-id.html`](fish-id.html): 물고기 등록증 발급소 화면. [브라우저에서 바로 보기](https://r-ldo.github.io/ai-learning261221/labs/day03/fish-id/fish-id.html)
- [`script.md`](script.md): 발급소를 약 2분 동안 소개하는 스크립트

발급소는 사람이 칠한 정답 그림으로 미리 계산한 판정을 보여 줍니다. 사진을 올리면 학습한 모델이 브라우저 안에서 물고기를 찾아 심사합니다. 올린 사진은 서버로 보내지 않습니다.

자료는 SUIM입니다. Islam 외(2020), Semantic Segmentation of Underwater Imagery. `SUIM.zip`은 이 저장소에 없으니 따로 받아 노트북 옆에 두고 실행하세요.

두 노트북에서는 SUIM 사진과 정답 그림이 보이는 이미지 출력을 지웠습니다. 숫자, 글, 그래프 출력은 그대로입니다.

`fish-id.html`에 들어 있는 사진은 SUIM 자료이고 출처는 https://github.com/xahidbuffon/SUIM 입니다. 라이선스 원문은 [`SUIM-LICENSE.txt`](SUIM-LICENSE.txt)에 있습니다.

코드와 글을 만들 때 AI(Claude)의 도움을 받았습니다.
