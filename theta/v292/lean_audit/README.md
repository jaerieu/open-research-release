# Lean 4.36.0 재현 안내

2026-12-26, Linux x86-64에서 복구된 `v2.9.2-deductive-hardening` 브랜치의 커밋 `a04ec49f63e8945ef69e2f16f3658c3bb511cf5e`를 확인했다. `v292`는 복구본 구분용 폴더명이다. Git 기준은 `v2.9.1-10-ga04ec49`, Python 패키지 버전은 `2.9.1`, Lean 패키지 버전은 `0.1.0`이다. 이 기록은 v2.9.5 검증에 사용할 수 없다.

## 원본 정리와 이번 감사의 추가 검사

복사한 작업 폴더의 `v292/lean_verify`에서 실행한다. Git, elan, Python 3가 필요하다. 첫 실행에서는 Lean과 공개 의존성을 다운로드한다. 이 검사에서 기존 Mathlib 캐시를 사용했고 ThetaV3는 새로 컴파일했다.

```bash
set -eu
lean --version
lake --version
lake exe cache get $(awk '/^(public )?import (all )?Mathlib\./ {print $NF}' ThetaV3/*.lean | sort -u)
lake build
python3 ../lean_audit/verify.py
```

성공하면 `PASS | Theta 66 | positive control 1 | rejections 16 | certified negations 16`을 출력한다. `theta.json`은 버전, 의존성, 파일 해시와 정리 목록을 기록한다. `theta-build.txt`는 15개 모듈의 공개 정리 66개에 대한 공리 출력과 빌드 결과다. 로그의 작업 수는 의존성을 포함한다. 정리의 가정은 원문 각 `public theorem`의 타입에서 읽어야 한다.

`check_probes.py`는 양성 대조를 먼저 실행하고 원래 부정 테스트 16개를 한 파일에 모아 오류 행을 검사한다. `../lean_verify/probes.json`에는 각 오류의 첫 줄이 있다. 컴파일 실패만으로 명제의 거짓을 결론지을 수 없으므로, 이번 감사에서 각 명제 P에 대한 ¬P의 증명을 `ProbeNegations.lean`에 별도로 작성했다. `verify.py`는 원래 명제와 괄호 안의 내용을 문자 단위로 비교한 뒤 증명을 실행하고 `probe-negations.txt`의 허용 공리 목록과 대조한다. 이 보충 증명은 원래의 66개에 합산하지 않는다. 검증 결과는 명시된 정의와 가정 아래 성립하며 물리적 해석이나 관측 자료의 정확도까지 보증하지 않는다.

## Physlib 공개 모듈 확인

아래는 공개 라이브러리의 API를 검사하는 독립 예제다. 원래의 `PhyslibBridge` 증명은 포함하지 않는다. 이 안내 파일이 있는 디렉터리에서 별도 작업 폴더를 사용한다. 앞의 ThetaV3 빌드와 분리한다.

```bash
set -eu
audit_dir="$PWD"
work_dir="$(mktemp -d)"
git clone --depth 1 --single-branch --branch v4.36.0 \
  https://github.com/leanprover-community/Physlib.git "$work_dir/Physlib"
cd "$work_dir/Physlib"
test "$(git rev-parse HEAD)" = 7d983883c51c3b2519026b9fff4a1d9d6bc44ad2
lake exe cache get $(cat "$audit_dir/mathlib-imports.txt")
export LAKE_CONFIG="$PWD/lake-cache.toml"
lake cache get --mappings-only --rev="$(git rev-parse HEAD)" \
  --scope=physlib-master/leanprover-lean4-v4.36.0/physlib
lake build $(awk '/^import /{print $2}' "$audit_dir/PhyslibImports.lean")
lake env lean "$audit_dir/PhyslibImports.lean"
```

위 명령은 해당 버전의 공개 캐시를 활용한다. 캐시 서비스가 중단되면 `export LAKE_CONFIG`와 `lake cache get`을 생략하고 같은 공개 소스에서 대상 모듈을 빌드할 수 있다. 마지막 명령은 표준모형 이상 상쇄, 로런츠 변환 및 양자 상태 관련 공개 선언 8개의 타입을 표시한다. 대상은 [Physlib v4.36.0](https://github.com/leanprover-community/Physlib/tree/7d983883c51c3b2519026b9fff4a1d9d6bc44ad2)이다. `mathlib-imports.txt`는 대상 모듈의 의존 관계에서 찾은 Mathlib import 목록이며 캐시 준비 시간 단축에 쓴다.

[검사 결과](physlib.json)와 [타입 출력](physlib-imports.txt)은 공개 모듈 8개 확인에 대한 증거다. 같은 커밋의 공식 캐시로 대상 및 관련 모듈 98개를 불러왔다. [별도 소스 빌드](physlib-source-build.txt)로 비교한 98개 모듈의 `.olean`은 모두 공식 캐시와 SHA-256이 일치했다. 공개 선언 8개의 타입 출력도 바이트가 동일했다. 보고된 사용자의 브리지 정리 3개는 원본이 없으므로 검증 수 0개로 기록했다.

이 폴더의 감사 스크립트와 보충 Lean 파일은 AI를 활용하여 작성했다. 원래 저자에게 추가 증명을 귀속하지 않는다.
