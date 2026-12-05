"""
NetSage AI - application service layer.

Every piece of business logic the UI needs lives here, not in the Streamlit
pages. The pages read like a description of the screen; the decisions happen
in these modules. That separation is what makes the logic testable without a
browser, and it is why `tests/test_services.py` can exercise the whole
application without starting Streamlit at all.

    case_service       load, search and describe cases (dataset + real labs)
    evidence_service   normalise pasted/uploaded evidence, locate screenshots
    diagnosis_service  run rules + AI, cache results for the session
    review_service     record and read human decisions, enforce the rules
    analytics_service  every number the Analytics page and dashboard show
"""
