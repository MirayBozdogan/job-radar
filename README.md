# Job Radar

Follow companies and get an email when they open a job that fits you.

Career pages are easy to forget. Choose your kind of work, from hotels and sales to health and software. Job Radar checks the companies every hour, shows the jobs that fit, and lets you track what you saved and applied to.

## How it works

```
EventBridge Scheduler ── Lambda (scanner) ── SES ── your inbox
                              │
                          DynamoDB
                              │
Browser ── CloudFront ── API Gateway ── Lambda (api)
               └── S3 (React panel)
```

1. Every hour the scanner reads the public job boards of the companies you follow.
2. It compares them with the stored jobs. New jobs that match your filters are sent in one email.
3. In the panel you move jobs to Saved, Applied or Dismissed, and change companies and filters.

Some details:

- Jobs that were already open when you follow a company appear in the panel, but are not emailed.
- If an email cannot be sent, its jobs stay marked and the next scan tries again.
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

Open http://localhost:8000. The job boards are checked every hour while it runs. Emails are printed in the terminal instead of being sent, and your data is kept in `backend/.local/data.json`.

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
terraform apply -var email_address=you@example.com
aws s3 sync ../frontend/dist "s3://$(terraform output -raw bucket)" --delete
terraform output -raw access_key
```

AWS emails you a confirmation link. Open it, or the job emails cannot be sent. Then open the address from `terraform output url` and enter the access key.

## Limitations

- Only companies that use [Greenhouse](https://www.greenhouse.com), [Lever](https://www.lever.co) or [SmartRecruiters](https://www.smartrecruiters.com) can be followed.
- For SmartRecruiters, only jobs in Turkey are read. Change `COUNTRY` in [boards.py](backend/src/boards.py) for another country.
- It has one user. Anyone with the access key can see and change everything.
- The access key is stored in the Terraform state, so keep the state private.
