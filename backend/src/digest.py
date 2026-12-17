"""Build and send the email about new jobs."""

import os
from html import escape

import boto3


def place(job):
    return " · ".join(filter(None, (job["company"], job["location"])))


def build(jobs):
    count = len(jobs)
    subject = f"{count} new job{'' if count == 1 else 's'} on your radar"
    text = "\n\n".join(
        f"{job['title']}\n{place(job)}\n{job['url']}" for job in jobs
    )
    rows = "".join(
        '<tr><td style="padding:14px 0;border-top:1px solid #dfe3e0">'
        f'<a href="{escape(job["url"])}" style="color:#0b6b4f;font-size:16px;font-weight:600;'
        f'text-decoration:none">{escape(job["title"])}</a><br>'
        f'<span style="color:#5c6661;font-size:14px">{escape(place(job))}</span></td></tr>'
        for job in jobs
    )
    html = (
        '<div style="max-width:560px;margin:0 auto;padding:24px;background:#ffffff;'
        'color:#17201c;font-family:Helvetica,Arial,sans-serif">'
        f'<h1 style="font-size:20px;margin:0 0 16px">{escape(subject)}</h1>'
        f'<table role="presentation" width="100%" cellspacing="0">{rows}</table></div>'
    )
    return {"subject": subject, "text": text, "html": html}


def send(message):
    address = os.environ["EMAIL_ADDRESS"]
    boto3.client("sesv2").send_email(
        FromEmailAddress=address,
        Destination={"ToAddresses": [address]},
        Content={
            "Simple": {
                "Subject": {"Data": message["subject"]},
                "Body": {"Text": {"Data": message["text"]}, "Html": {"Data": message["html"]}},
            }
        },
    )
