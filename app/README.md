# Streamlit app

This is the research demo. The production-style web app (FastAPI service, installable web front end, feedback
and rating screens, nightly outcome check) lives in `../web/` and `../src/kenya_rain/api/`; see
[`../docs/deployment.md`](../docs/deployment.md).

```bash
make train          # creates models/rain_model.joblib
make app            # streamlit run app/streamlit_app.py
```

**Deploying to Streamlit Community Cloud:** point it at `app/streamlit_app.py`, and make sure
`models/rain_model.joblib` and `models/model_metadata.json` are committed (they are
un-ignored in `.gitignore`). Streamlit Cloud installs only the first dependency file it finds, starting in the app's own folder, so
`app/requirements.txt` (pinned to the versions the model was trained with) is used, not the root file.
In the app's Advanced settings choose **Python 3.11**; it cannot be changed after deploying.
Keep the attribution footer and the "not an official forecast" notice.
