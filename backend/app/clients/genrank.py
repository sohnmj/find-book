"""GenRank API v2. 한 번에 여러 질문을 받고, 한도는 질문 수만큼 차감된다."""
import httpx

URL = "https://www.genrank.com/api/v2/questions/results"


class StaleAnswer(Exception):
    """GenRank가 예전에 계산한 답을 보냈다. 이번 주 답으로 저장하면 안 된다."""


def question_results(slugs, key):
    response = httpx.get(URL, params={"slugs": ",".join(slugs), "language": "ko"},
                         headers={"Authorization": f"Bearer {key}",
                                  "Accept-Encoding": "gzip"},  # brotli는 큰 응답을 풀다 실패한다
                         timeout=60)
    response.raise_for_status()
    if computed_at := response.headers.get("X-GenRank-Stale"):
        raise StaleAnswer(computed_at)
    return response.json()
