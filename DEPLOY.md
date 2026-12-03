# Deploy SpeakUp to AWS Lightsail (step by step)

This guide puts SpeakUp on one small AWS server (**Lightsail**), in the **Sydney** region (`ap-southeast-2`). The server runs the database, the backend and the website in Docker, the same way your Mac does.

**Cost:** about **$12/month** (the 2 GB plan). Your AWS free credits cover this for a while. Your $10 budget alert will warn you before you go over.

**Before you start, you need:**
- Your AWS account, signed in (done).
- The project pushed to GitHub (see "Step 2").
- Your AI key (Gemini or Anthropic), if you want the AI features.
- About 60 minutes.

> **Important limitation:** this first version runs on a plain **http://** address. Browsers only allow the **microphone** (voice chat) on **https://** sites, so voice chat won't work until we add HTTPS with a domain name (Part 2 below). Everything else works.

---

## Part 1: Launch the server

### Step 1: Create the Lightsail instance

1. Open **https://lightsail.aws.amazon.com** while signed in to AWS.
2. Make sure the region at the top is **Sydney (ap-southeast-2)**.
3. Click **Create instance**.
4. Choose:
   - **Platform:** Linux/Unix
   - **Blueprint:** OS only → **Ubuntu 24.04 LTS**
   - **Launch script:** leave empty
   - **SSH key pair:** leave the default
   - **Instance plan:** the **$12 USD/month** plan (2 GB memory)
   - **Instance name:** `speakup`
5. Click **Create instance** and wait until it shows **Running**.

### Step 2: Put the project on GitHub

The server downloads the code from GitHub. Your repository is private, so the server needs permission.

1. On your Mac, push the latest commits from **GitHub Desktop** (**Push origin**).
2. In the repository on GitHub, open **Settings → Deploy keys → Add deploy key**. Leave "Allow write access" **unticked**. Paste the public key from Step 4 below when you have it (you'll come back to this step).

### Step 3: Give the server a fixed address

Without this, the address changes when the server restarts.

1. In Lightsail, open **speakup → Networking → Create static IP**.
2. Attach it to `speakup`. Write the address down. This guide calls it **YOUR_IP**.

### Step 4: Open the firewall

1. In Lightsail, open **speakup → Networking → IPv4 Firewall**.
2. Make sure there are these rules:
   - **SSH**, port 22 (already there)
   - **HTTP**, port 80 — click **Add rule** if missing.

### Step 5: Connect to the server

Click **Connect using SSH** on the instance page. A browser terminal opens. Everything from here on is typed in that window.

### Step 6: Install Docker

Copy each command, paste it, and press Enter. Wait for each one to finish.

```bash
sudo apt-get update
```

```bash
sudo apt-get install -y docker.io docker-compose-v2 git
```

```bash
sudo usermod -aG docker ubuntu
```

Log out of the browser terminal and connect again (so the new group applies). Check it works:

```bash
docker compose version
```

It should print a version number.

### Step 7: Download the project

First create a key on the server, so it can read your private GitHub repository:

```bash
ssh-keygen -t ed25519 -f ~/.ssh/speakup_deploy -N ""
```

```bash
cat ~/.ssh/speakup_deploy.pub
```

Copy the whole line that starts with `ssh-ed25519`. Go to GitHub → your repository → **Settings → Deploy keys → Add deploy key**. Paste it, give it the title `lightsail`, and save (leave write access unticked).

Then, on the server:

```bash
printf 'Host github.com\n  IdentityFile ~/.ssh/speakup_deploy\n  StrictHostKeyChecking accept-new\n' >> ~/.ssh/config
```

```bash
git clone git@github.com:prasanna-engineer/speakup.git
```

```bash
cd speakup
```

### Step 8: Create the secret settings file

The real settings stay only on the server. Make the file from the example:

```bash
cp .env.prod.example .env.prod
```

Make the secrets:

```bash
python3 -c "import secrets; print('DB_PASSWORD=' + secrets.token_hex(16))"
```

```bash
python3 -c "import secrets; print('JWT_SECRET=' + secrets.token_hex(32))"
```

Open the file to edit it:

```bash
nano .env.prod
```

Set these lines (replace the example values; use the two lines you just generated for `DB_PASSWORD` and `JWT_SECRET`):

```
APP_ENV=production
DB_PASSWORD=paste-the-generated-db-password
JWT_SECRET=paste-the-generated-jwt-secret
FRONTEND_URL=http://YOUR_IP
CORS_ORIGINS=http://YOUR_IP
AI_PROVIDER=gemini
GEMINI_API_KEY=paste-your-gemini-key
GEMINI_MODEL=gemini-3.5-flash-lite
EMAIL_BACKEND=console
```

Replace `YOUR_IP` with your static IP from Step 3. Save with **Ctrl+O**, Enter, then **Ctrl+X**.

> Never share `.env.prod`. It holds your secrets. Git ignores it, so it isn't uploaded.

### Step 9: Start SpeakUp

```bash
docker compose -p speakup-prod -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

The first build takes several minutes. When it finishes, check that everything is running:

```bash
docker compose -p speakup-prod -f docker-compose.prod.yml --env-file .env.prod ps
```

All three services (`db`, `backend`, `web`) should say **Up**. The `db` one should say **healthy**.

Load the starter content (the first time only):

```bash
docker compose -p speakup-prod -f docker-compose.prod.yml --env-file .env.prod exec backend python -m app.seed
```

### Step 10: Open it

In your browser, go to **http://YOUR_IP**. You should see the SpeakUp home page. Sign up with a new account and try it.

---

## Everyday tasks

**See the logs** (to find errors):

```bash
docker compose -p speakup-prod -f docker-compose.prod.yml --env-file .env.prod logs backend --tail 50
```

**Update to the newest code** (after you push changes from your Mac):

```bash
cd ~/speakup
```

```bash
git pull
```

```bash
docker compose -p speakup-prod -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

```bash
docker compose -p speakup-prod -f docker-compose.prod.yml --env-file .env.prod exec backend alembic upgrade head
```

The last command applies any new database changes. It's safe to run every time.

**Stop SpeakUp:**

```bash
docker compose -p speakup-prod -f docker-compose.prod.yml --env-file .env.prod down
```

This keeps your data. Don't add `-v` to that command, because `-v` deletes the database.

---

## Backups (do this before real users arrive)

**1. Lightsail snapshot (weekly, about $1/month).** In Lightsail: **speakup → Snapshots → Create snapshot**. Turn on automatic snapshots if you can.

**2. Database dump (run once a week, on the server):**

```bash
mkdir -p ~/backups
```

```bash
docker compose -p speakup-prod -f docker-compose.prod.yml --env-file .env.prod exec -T db pg_dump -U speakup speakup | gzip > ~/backups/speakup-$(date +%F).sql.gz
```

Copy the file to your Mac if you want a second copy.

---

## Costs and cleaning up

- **Lightsail:** about $12/month while the server runs. You can stop it in Lightsail to pause charges, or delete it when you're finished.
- **AI:** Gemini has a free daily limit. Anthropic charges per use.
- **Budget alert:** you'll get an email at $8 of the $10 limit.
- **Delete everything:** in Lightsail, open the instance and choose **Delete**. Delete the static IP too. Your snapshots are kept until you delete them.

---

## Part 2: HTTPS (needed for voice chat)

This needs a **domain name** (for example from Route 53 or any registrar, about $10–15 a year). It's a short job: point the domain at YOUR_IP, add a small web server called **Caddy** that gets a free HTTPS certificate automatically, and set `FRONTEND_URL` and `CORS_ORIGINS` to `https://your-domain`. We'll do that together after Part 1 works.

---

## Troubleshooting

| What you see | What to do |
|---|---|
| The page doesn't open at all | Check the instance is **Running** and port 80 is open in the Lightsail firewall |
| "502 Bad Gateway" | The backend isn't running. Check the logs command above |
| Database errors on start | Make sure `DB_PASSWORD` in `.env.prod` didn't change after the first start. If you changed it, delete the database volume (`down -v`) and start again. This wipes data, so only do it on a new server |
| AI says the key is wrong or the limit is reached | Check `GEMINI_API_KEY` in `.env.prod`, then restart the backend container |
| Changes don't appear after pushing | Run the **Update** commands above (the `--build` step rebuilds the code) |
| Login says "too many wrong passwords" | Wait 15 minutes, or use Forgot password |
