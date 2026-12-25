# ZQ-TMAC · Q3_ZQ

**SDK ZQT3 / llama.cpp 6a72ead8115d17ffe8d37bd32d49cd1135548f96** · 2026-12-26 · 로컬 검토본

파일 저장 비용과 실제 계산 처리량을 함께 줄일 수 있는가?

SDK의 가중치당 비트와 ggml 블록의 모든 필드를 포함한 비트는 다르다. ggml 블록은 114바이트 × 8 / 256이다. FP16 반올림 올림수가 지수에 전파돼야 한다.

## 주장과 한계

- **CPU-01 · REFUTED** 구 FP16 변환에서 1.9999가 1로 복원된다. 반올림 올림 처리가 틀렸다.
- **CPU-02 · VERIFIED** 수정 후보의 유한 FP16 왕복과 426008바이트 직렬화 및 CRC 변조 거부가 통과했다.
- **CPU-03 · VERIFIED** ggml 독립 비교 612건이 일치했다. SDK payload는 3.25, ggml 블록은 3.5625 비트/가중치다.
- **CPU-04 · REFUTED** 16384블록에서 Q3_ZQ가 Q3_K보다 항상 빠르다는 해석은 이 환경의 중앙값 7.243 대 8.214 GW/s와 모순된다.
- **CPU-05 · UNVERIFIED** 모델 전체의 품질과 생성 속도 및 ARM 경로는 미검증이다.

## 재실행

Ryzen 5 3500U, GCC, AVX2/FMA, OpenMP. 다른 CPU에 성능값을 전이할 수 없다.

    sh test.sh

직렬화 크기·CRC 및 612개 블록 정확 비교, 처리량은 관찰값. [결과](io.json) · [입력과 코드 해시](SHA256SUMS.txt)

## 재현 순서

[llama.cpp 기준 커밋](https://github.com/ggml-org/llama.cpp/tree/6a72ead8115d17ffe8d37bd32d49cd1135548f96)을 별도 디렉터리에 준비한다. 이 디렉터리에서 다음을 실행한다. 첫 두 명령은 입력 경로를 지정하는 예다.

    kit=$PWD
    cd /path/to/llama.cpp
    git apply --check "$kit/GGML_TYPE_Q3_ZQ_FINAL_CLEAN.patch"
    git apply "$kit/GGML_TYPE_Q3_ZQ_FINAL_CLEAN.patch"
    cmake -S . -B build -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_TOOLS=OFF -DLLAMA_BUILD_SERVER=OFF -DGGML_NATIVE=OFF -DGGML_CCACHE=OFF -DCMAKE_BUILD_TYPE=Release
    cmake --build build --target ggml -j2
    python3 "$kit/differential.py" build/bin/libggml-cpu.so
    python3 "$kit/compare.py" build/bin

규모 16과 16384 블록을 분리했다. 시드 19에서 큰 쪽의 9회 중앙값을 비교했다. Q3_ZQ와 Q3_K의 SQNR은 각각 16.344, 16.432 dB다. Q3_K는 3.4375 bpw다. 작은 블록에서 순위가 바뀌므로 메모리 접근 비용도 별도로 측정한다. [T-MAC](https://arxiv.org/abs/2407.00088)의 선행 저비트 테이블 계산과 비교하려면 같은 하드웨어와 품질 기준이 필요하다. 이 패치는 기존 ggml의 MIT 고지를 유지한다. SDK의 FP16 수정은 입출력 시험 경로에 적용했다. 제품 전체 변환기의 수정을 뜻하지 않는다.

## 후속 실험

Q3_K와 같은 스레드·컨텍스트·입력에서 perplexity, 프롬프트와 생성 속도, RSS를 30회 비교한다. 품질 허용 범위를 먼저 고정하고 속도 구간이 겹치면 우위 주장을 유보한다. ARM 초안은 실기기에서 별도 검증한다.

[인수인계](HANDOVER.json) · [기여와 권리](../LICENSE) · [전체 주장](../CLAIM_LEDGER.md)
