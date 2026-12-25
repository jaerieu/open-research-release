# PQC / Qudit Margin · CryptographyTube-Safe-Local

**Live / Immutable / V2 / V3 · OpenSSL 3.5.5** · 2026-12-26 · 로컬 검토본

보관본의 무결성과 표준 공급자의 정상 동작을 구분할 수 있는가?

SHA-256은 보존본 대조, ZIP CRC는 읽기 오류 확인에 쓴다. 표준 공급자의 일회용 키로 캡슐화와 역캡슐화를 수행하고 공유값만 비교한다.

## 주장과 한계

- **DEF-01 · VERIFIED** V3 로컬 235개 파일과 동봉 목록이 일치하고 보관된 두 복사본의 목록과 압축본 해시가 일치한다.
- **DEF-02 · PARTIALLY_VERIFIED** Live 동결 목록의 197행 중 109행을 해시로 연결했다. 원래 상대 경로와 나머지 88행은 미해결이다.
- **DEF-03 · VERIFIED** CryptographyTube ZIP 파일 2558개의 CRC 및 읽기를 확인했다. 프로그램 동작은 검사 대상에서 제외했다.
- **DEF-04 · VERIFIED** 표준 OpenSSL 한 공급자의 ML-KEM 세 파라미터에서 일회용 공유값 32바이트가 각각 일치했다.
- **DEF-05 · UNVERIFIED** 별도 V1 원본의 식별과 프로젝트 구현의 표준 적합성은 확정되지 않았다.

## 재실행

OpenSSL 3.5.5, Linux. 원본 아카이브와 프로젝트 코드는 배포 후보에서 제외했다.

    python3 roundtrip.py

각 32바이트 완전 일치. [결과](roundtrip.json) · [입력과 코드 해시](SHA256SUMS.txt)

## 범위

[FIPS 203](https://csrc.nist.gov/pubs/fips/203/final)과 [OpenSSL pkeyutl](https://docs.openssl.org/3.5/man1/openssl-pkeyutl/)의 정상 동작을 대조한다. 표준 도구의 응답만 출력하며 일회용 키와 비밀값을 로그로 남기지 않는다. 이 실험으로 연구용 구현의 표준 적합성이나 실제 보안 수준을 판단할 수 없다. 보존 집계의 원자료는 검토자에게만 있으며 공개용 검산 대상은 DEF-04로 한정한다.

## 후속 실험

원래 동결 목록의 기준 경로를 복원하고 미연결 항목을 별도 분류한다. 공개 표준의 적합성 시험과 별도 공급자 간 정상 입출력 검사를 분리한다.

[인수인계](HANDOVER.json) · [기여와 권리](../LICENSE) · [전체 주장](../CLAIM_LEDGER.md)
