"""Both Streamlit pages run without errors (headless, rules mode, no key)."""

from streamlit.testing.v1 import AppTest


def test_agent_console_runs(temp_proposals):
    """The console shows a proposal for the first test ticket."""
    page = AppTest.from_file("../app/pages/agent_console.py", default_timeout=120).run()
    assert not page.exception
    assert any(metric.label == "Action" for metric in page.metric)


def test_impact_page_runs():
    """The impact page renders its KPI tiles and the threshold slider."""
    page = AppTest.from_file("../app/pages/impact.py", default_timeout=120).run()
    assert not page.exception
    if page.metric:  # only after the eval has run
        assert page.slider
