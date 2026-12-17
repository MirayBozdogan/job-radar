# Job Radar

Follow companies and get an email when they open a job that fits you.

![Following companies, choosing a field and its areas, saving jobs and switching themes](docs/demo.gif)

Career pages are easy to forget. Choose your kind of work, from hotels and sales to health and software. Job Radar checks the companies every hour, shows the jobs that fit, and lets you track what you saved and applied to.

The panel is in Turkish and English, with four color themes.

## How it works

```
EventBridge Scheduler ── Lambda (scanner) ── SES ── users' inboxes
                              │
                          DynamoDB
                              │
Browser ─┬─ CloudFront ─┬─ API Gateway ── Lambda (api)
         │              └─ S3 (React panel)
         └─ Cognito (sign-in)
```

1. Users sign in with Cognito, choose their kind of work and follow companies.
2. Every hour the scanner reads the public job boards of all followed companies and stores new jobs.
3. Users who want emails get one with the new jobs that match their own filters.
4. In the panel they save jobs, open a job's page to apply, and keep track of their applications.

Some details:

- Jobs that were already open when you follow a company appear in the panel, but are not emailed.
- Companies and jobs are stored once for everybody. Filters, followed companies and marked jobs belong to one user.
- Passwords go from the browser to Cognito. The API only sees a token, which API Gateway checks first.
- Emails are off until a user turns them on. If one cannot be sent, the next scan tries again.
- Users can delete their account and everything stored about them.
- If a board cannot be read, its jobs are left as they are instead of being closed.
- Fields of work are lists of English and Turkish words in [fields.py](backend/src/fields.py), chosen by looking at real job titles.
- Filters match whole words and ignore Turkish letters: `intern` does not match "International", and `Istanbul` matches "İstanbul". End a word with `*` to match every ending: `mühendis*` matches "Mühendisi".

## Run it on your computer

You need Python 3.11 and Node.js 22 or newer. No AWS account is needed: [moto](https://github.com/getmoto/moto) provides an in-memory fake of DynamoDB.

```sh
cd frontend
npm install
npm run build

cd ../backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python local.py
```

Open http://localhost:8000. The job boards are checked every hour while it runs. Sign-up works without AWS too: [local_users.py](backend/local_users.py) stands in for Cognito, and the confirmation code is always `123456`. Emails are printed in the terminal instead of being sent, and your data is kept in `backend/.local`.

To work on the panel, also run `npm run dev` in `frontend`.

## Test

```sh
cd backend
pytest
```

## Deploy

The Terraform files in [infra](infra) describe the whole setup, but it has not been deployed to a real AWS account yet. `terraform apply` creates real resources that may cost money, depending on your AWS plan and usage. `terraform destroy` removes them.

```sh
(cd frontend && npm run build)
(cd backend/src && zip -qr ../../infra/lambda.zip . -x '*__pycache__*')
cd infra
terraform init
terraform apply -var sender=you@example.com
aws s3 sync ../frontend/dist "s3://$(terraform output -raw bucket)"
terraform output -raw url
```

AWS emails a confirmation link to the sender address. Open it, or the job emails cannot be sent.

A new AWS account can only email confirmed addresses, and Cognito sends only a small number of codes a day. Before opening the site to everybody, ask AWS for production access to SES and let Cognito send through it.

## Limitations

- Only companies that use [Greenhouse](https://www.greenhouse.com), [Lever](https://www.lever.co) or [SmartRecruiters](https://www.smartrecruiters.com) can be followed.
- For SmartRecruiters, only jobs in Turkey are read. Change `COUNTRY` in [boards.py](backend/src/boards.py) for another country.
- The scanner handles all companies and emails in one run, which is fine for a small number of users. Many users would need a queue.
