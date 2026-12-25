from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_preview_is_independent_and_leaves_accepted_scores_alone():
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    assert not app.exception
    initial = app.dataframe[0].value.copy()
    assert len(app.checkbox) == 3
    app.checkbox[0].check().run()
    assert "preview +3 (holding-strong)" in str([m.value for m in app.markdown])
    app.checkbox[1].check().run()
    assert "preview +1" in str([m.value for m in app.markdown])
    app.checkbox[2].check().run()
    assert "preview +2" in str([m.value for m in app.markdown])
    app.checkbox[1].uncheck().run()
    assert "preview +1" in str([m.value for m in app.markdown])
    app.checkbox[0].uncheck().run()
    assert "preview +3" not in str([m.value for m in app.markdown])
    assert app.dataframe[0].value.equals(initial)
    assert not app.exception
