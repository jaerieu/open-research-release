# AVS · Autonomous Venture Studio

AVS organizes multi-agent research, record recovery and offline product experiments. This snapshot contains the Python 0.2.0 quota advisor, tests and an account-free replay. It includes no model weights, live credentials or hosted service.

## 연구 목적과 설계

여러 AI의 사용 한도를 공동으로 쓰면서 같은 작업을 중복 제출하지 않고, 담당자가 바뀌어도 이전의 판단을 검토할 수 있게 하는 것이 목표다. 설계상 Axi는 작업을 배분한다. 한 산출물은 한 담당자가 갱신하고 다른 검토자가 입력과 결과를 대조한다. **이 배포 후보에서 직접 실행 가능한 부분은 한도 권고기와 그 테스트다.** 각 사업 실험과 로컬 추론 시스템은 아래의 역사적 사례에 포함했다.

- **AVS-01 · VERIFIED** — 2026-12-23 운영 결정 DEC-33은 Axi의 중심을 OpenClaw에서 Antigravity의 Orchestrator Neon으로 옮기고 복구 경로로 OpenClaw를 유지했다. 이전 지시를 모두 누적하는 대신 현재 공통 정책과 프로젝트별 현재 상태·다음 과제를 읽는다. 당시 기록에 새 대화 재개와 모바일 인수 시험이 남아 있다. 이번 확인은 결정과 기록에 한정된다.
- **AVS-10 · VERIFIED** — 당시 연구 등록부의 고유한 실행 ID는 27개다. 회수 표시는 24개다. 나머지는 실행하지 않은 과제, 종료된 시험, 결과 미회수 검토 각 한 개다. 회수 여부와 결과의 타당성은 별개의 속성이다.
- **AVS-08 · UNVERIFIED** — 장기 무인 운영의 신뢰도, 자동화로 절약한 비용, 로컬 모델의 실제 처리량과 품질은 이 자료로 확정할 수 없다.

## 한도 권고기 0.2.0

`avs_quota_cli.py`와 `python3 -m avs_quota`가 같은 CLI에 연결된다. `manual_snapshot.py` 또는 선택적 수집기에서 얻은 관측값을 정규화한 뒤 `storage.py`가 프로젝트 내부 SQLite에 보관한다. `pools.py`는 공유 한도에 대해 기록된 창과 소스 중 가장 불리한 상태와 최저 잔여율을 사용한다. 미기록 구성원의 용량은 추정하지 않는다. `recommender.py`가 총괄·코딩·검증·조사·경량 작업별 순위를 계산한다. 실제 배정은 실행하지 않는다.


새 사본의 이 디렉터리에서 실행한다. 위조된 CLI 응답과 임시 데이터베이스를 사용하므로 별도 계정이 필요 없다. 실사용 수집기 명령은 이 재현 절차에서 사용하지 않는다.

```sh
python3 -B -m unittest discover -s tests -t . -v
```

**AVS-03 · VERIFIED** — 잔여율을 백분율 단위의 r, 코드에 고정된 작업 적합도를 a라고 하면 후보 점수는 다음과 같다.

```text
round(0.55 * (r / 100) + 0.45 * a - 0.25 * I(low), 4)
```

고갈·기한 만료·잘못된 입력·미확인 상태는 후보에서 제외한다. 유효한 창에서 0 < r < 15이면 low다. 적합도와 가중치는 설계자가 선택한 값이다. 모델 품질의 실측값이나 성공 확률로 해석할 근거가 없다.

아래 독립 확인은 수동 입력 한 개와 조사 작업(a = 0.88)을 사용한다. 잔여율이 14.99%에서 15%로 오를 때 점수는 0.2284에서 0.4785로 뛴다. 이 차이의 대부분은 경계에서 감점이 사라져 생긴다. 100%여도 기본 유효기간 3시간이 지나면 추천에서 빠진다.

```python
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path

t = '2026-12-25T00:00:00Z'
for pct, now, expected in [
    (0, t, None), (14.99, t, ('low', 0.2284)),
    (15, t, ('healthy', 0.4785)), (100, t, ('healthy', 0.946)),
    (100, '2026-12-25T03:00:01Z', None)
]:
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
        db = Path(folder) / 'demo.sqlite3'
        def run(command, when, *args):
            return json.loads(subprocess.check_output([
                sys.executable, '-B', '-m', 'avs_quota', command, '--json',
                '--db', str(db), '--now', when, *args]))
        run('record-manual', t, '--source', 'gemini_app', '--window', 'daily',
            '--remaining', str(pct), '--observed-at', t)
        before = hashlib.sha256(db.read_bytes()).digest()
        result = run('recommend', now, '--work-type', 'research')
        assert result['read_only'] and not result['dispatch_performed']
        assert not result['external_calls_performed']
        assert hashlib.sha256(db.read_bytes()).digest() == before
        item = result['recommendations']['research']['primary']
        actual = (item['status'], item['total_score']) if item else None
        assert actual == expected, (pct, now, actual, expected)
        print(pct, now, actual)
```

## 별도 보존한 연구와 후속 실험

| 주장 | 확인 범위 |
| --- | --- |
| AVS-09 · VERIFIED | 비개발 분야 네 가지(육아, 여성 생활, 반려동물, 부품)의 발굴 자료에서 탈락 17건과 잔존 12건을 집계했다. 두 후속 키트에서 실제 고객 행은 0건이었다. |
| AVS-04 · REPRODUCED | 보관된 PartLanded AU 다품목 총비용 계산기의 23개 테스트와 FlatLayFit AU 의류 실측 카드 생성기의 22개 테스트가 Node.js 24.24.0에서 통과했다. 이 키트 원본은 여기에 포함하지 않았다. |
| AVS-05 · UNVERIFIED | 시장 수요, 유료 전환율, 실제 구매 총액 예측 정확도와 반품 감소 효과는 미확인이다. |
| AVS-06 · VERIFIED | 2026-12-23에 사업화 트랙은 보관으로, 자금 지원 신청은 연구 이후 대기로 기록됐다. |
| AVS-07 · VERIFIED | 로컬 GGUF 두 파일(5,582,522,112바이트와 13,789,770,464바이트)의 전체 SHA-256이 동봉값과 일치했다. 출처 인증, 모델 품질, 라이선스 검증은 이 시험 범위 밖이다. |

1. **한도 규칙 검토** — 기존 Python 환경에서 같은 관측열을 잔여율 14.99%와 15% 경계 양쪽에서 반복한다. 가중치가 같은 후보 둘의 순위 변경 횟수를 기록한다. 고정 감점·연속 감점·잔여율 단독 기준을 같은 입력으로 비교한다.
2. **업무 인수 검토** — 합성 작업 ID와 결과 해시를 사용해 기록 직전·직후에 프로세스를 종료한다. 새 작업자는 완료 ID의 중복 실행과 미완료 ID 누락을 각각 집계한다. 한 건이라도 있으면 해당 조건에서 단일 실행 보장을 기각한다. 새 AI를 비교할 때도 같은 기록을 입력한다.
3. **로컬 AI 검토** — 추론이 허용된 별도 실험에서 동일한 프롬프트·문맥 길이·스레드 수로 작은 모델부터 측정한다. 최대 상주 메모리, 스왑, 첫 토큰 지연, 생성 속도와 고정 정답셋 정확도를 함께 남긴다. 모델 파일 크기만으로 탑재 가능성을 판단하지 않는다.
4. **보관된 사업 실험** — 재개할 경우 실제 견적과 예시를 분리하고 익명화된 정답 자료로 계산 오차와 단위 변환을 먼저 검증한다. 외부 참가자가 없는 시험은 수요 평가에서 제외한다.

기여자는 새 입력과 기대 결과, 실패 사례, 실행 버전 및 누락된 검증 범위를 함께 기록한다. 실제 계정 사용량, 대화, 원본 데이터베이스, 모델 파일은 첨부하지 않는다. 이 문서는 AI를 활용한 2026-12-26의 독립 재검토 기록이다.
