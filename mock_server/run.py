"""모의 서버를 켠다.

    python mock_server/run.py
    python mock_server/run.py --port 8801   (포트를 바꿀 때)
"""
import sys
from pathlib import Path

# 이 파일이 든 폴더의 부모(crawling-lab/)에서 mock_server를 찾게 한다
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mock_server.app import main  # noqa: E402

sys.exit(main())
