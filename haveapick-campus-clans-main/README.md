# HAVEAPICK Campus Clans

A dark-themed Streamlit app for college clan lookup. Students enter an enrollment number to see their clan in an animated popup. The vote button opens a link set from the admin panel.

## Run locally

```bash
python3 -m pip install -r requirements.txt
streamlit run app.py
```

Open `http://localhost:8501`. Set up a local admin account with `python3 setup_admin.py`, then open `http://localhost:8501/admin-login`.

## Student data and settings

The public repository contains **code and brand assets only**. It does not contain an admin password, a student roster, or uploaded clan logos. On first run, the app generates a demo roster. From the admin page, you can upload and activate a real roster, edit clan names, and change the vote URL. The default vote URL is `https://haveapick.com/`.

The app writes its roster, logos, and settings to `data/`, which is ignored by Git. Streamlit Community Cloud does not guarantee that these files survive a restart. Use external storage before relying on admin uploads or vote-link changes for a real event.

## Deploy on Streamlit Community Cloud

1. Connect this GitHub repository at [share.streamlit.io](https://share.streamlit.io/).
2. Choose branch `main` and entrypoint `app.py`. Community Cloud reads `requirements.txt` automatically.
3. In **Advanced settings → Secrets**, set `ADMIN_USERNAME` and `ADMIN_PASSWORD_HASH` as root-level TOML keys. You can generate a salted hash locally with `python3 setup_admin.py` and copy only the `password_hash` value from the ignored `data/admin_config.json` file. Never commit the password or hash to Git.

Example secret names (replace the value with your own hash):

```toml
ADMIN_USERNAME = "your_admin_name"
ADMIN_PASSWORD_HASH = "pbkdf2_sha256$..."
```

The hosted admin page is at `/admin-login`. When credentials are supplied through Secrets, change them in Streamlit's Secrets settings. Streamlit Community Cloud is free, but apps sleep after 12 hours without traffic and wake when visited.

## Tests

```bash
python3 -m unittest discover -s tests -v
```
