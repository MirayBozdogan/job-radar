"""Build and send the email about new jobs."""

import os
from html import escape

import boto3

TEXTS = {
    "en": {
        "one": "1 new job on your radar",
        "many": "{count} new jobs on your radar",
        "footer": "You can turn off these emails in your Job Radar account.",
    },
    "tr": {
        "one": "Radarında 1 yeni ilan var",
        "many": "Radarında {count} yeni ilan var",
        "footer": "Bu e-postaları Job Radar hesabından kapatabilirsin.",
    },
}


def place(job):
    return " · ".join(filter(None, (job["company"], job["location"])))


def build(jobs, language):
    texts = TEXTS[language]
    subject = texts["one"] if len(jobs) == 1 else texts["many"].format(count=len(jobs))
    text = "\n\n".join(
        [f"{job['title']}\n{place(job)}\n{job['url']}" for job in jobs] + [texts["footer"]]
    )
    rows = "".join(
        '<tr><td style="padding:14px 0;border-top:1px solid #dde0ea">'
        f'<a href="{escape(job["url"])}" style="color:#2347c5;font-size:16px;font-weight:600;'
        f'text-decoration:none">{escape(job["title"])}</a><br>'
        f'<span style="color:#5b6172;font-size:14px">{escape(place(job))}</span></td></tr>'
        for job in jobs
    )
    html = (
        f'<div lang="{language}" style="max-width:560px;margin:0 auto;padding:24px;'
        'background:#ffffff;color:#181b26;font-family:Helvetica,Arial,sans-serif">'
        f'<h1 style="font-size:20px;margin:0 0 16px">{escape(subject)}</h1>'
        f'<table role="presentation" width="100%" cellspacing="0">{rows}</table>'
        f'<p style="margin:20px 0 0;color:#5b6172;font-size:13px">{escape(texts["footer"])}</p>'
        "</div>"
    )
    return {"subject": subject, "text": text, "html": html}


def send(address, message):
    boto3.client("sesv2").send_email(
        FromEmailAddress=os.environ["SENDER"],
        Destination={"ToAddresses": [address]},
        Content={
            "Simple": {
                "Subject": {"Data": message["subject"]},
                "Body": {"Text": {"Data": message["text"]}, "Html": {"Data": message["html"]}},
            }
        },
    )
