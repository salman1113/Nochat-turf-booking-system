# Deployment Guide (Render.com)

This project has been fully configured for a modern cloud-deployment pipeline using **PostgreSQL** and **Gunicorn**. 

The easiest and most robust free-tier service to host this Django application is **Render**.

## Step 1: Push your Code to GitHub
Ensure all your current code is pushed to a Github repository.
1. `git init`
2. Create a `.gitignore` file and ensure `.env` and `venv/` and `__pycache__/` and `db.sqlite3` are listed inside it.
3. Commit and push everything.

## Step 2: Prepare Render Dashboard
1. Create a free account at [Render](https://render.com/).
2. In the Render Dashboard, click **New +** and select **PostgreSQL**.
3. Name the database `turf_data_prod` and click Create.
4. Render will generate an "Internal Database URL" (it looks like `postgres://...`). Copy this.

## Step 3: Deploy the Web Service
1. In the Render Dashboard, click **New +** again and select **Web Service**.
2. Connect your GitHub account and select your Turf repository.
3. In the configuration:
   - **Environment:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
   - **Start Command:** `gunicorn turf_project.wsgi:application`

## Step 4: Environment Variables (The .env equivalent)
Render doesn't use your local `.env` file for security reasons. Inside the Web Service setup page (under Environment section), add these variables:
- `DEBUG` = `False`
- `SECRET_KEY` = *(Make up a random secure string)*
- `DATABASE_URL` = *(Paste the Internal Database URL from Step 2)*
- `ALLOWED_HOSTS` = `*`

## Step 5: Launch!
Click **Create Web Service**. Render will automatically clone your repo, install the dependencies, migrate the fresh Postgres database, package your static CSS, and launch your server!

Once the site is live, open the provided Render URL.
>**Note:** You will need to create a superuser for your live database to access things securely. You can do this by using Render's "Shell" tab on your Web Service dashboard and running `python manage.py createsuperuser`.
