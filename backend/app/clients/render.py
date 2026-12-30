"""Render 배포 훅. 화면에는 빌드할 때의 추천 도서가 들어 있어 수집한 뒤 다시 만들어야 한다."""
import httpx


def rebuild_site(hook):
    """훅 주소가 곧 비밀번호라서 주소가 담긴 예외를 로그에 남기지 않는다."""
    try:
        return httpx.post(hook, timeout=30).is_success
    except httpx.HTTPError:
        return False
