# Streamlit app

```bash
make train          # creates models/rain_model.joblib
make app            # streamlit run app/streamlit_app.py
```

**Deploying to Streamlit Community Cloud:** point it at `app/streamlit_app.py`, and make sure
`models/rain_model.joblib` and `models/model_metadata.json` are committed (they are
un-ignored in `.gitignore`). The root `requirements.txt` is used for the build.
Keep the attribution footer and the "not an official forecast" notice.
