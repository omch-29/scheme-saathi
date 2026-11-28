# Idea Brief: Scheme Saathi

**Team:** The Last Commit · **Team ID:** TM-7028B1D1F43 · **AWS Builder Center alias:** [your alias]
**Live prototype:** (https://d93xbh5q4ol2o.cloudfront.net/)

## The problem

India has many scholarships, fee concessions and welfare schemes, but the people who need them most often never
apply. The information is spread across many portals (National Scholarship Portal, MahaDBT, department sites),
written mostly in English, and full of rules about income, category, course type and marks. A first-generation
student has no easy way to learn "which of these is for me?", what documents to collect, or when to apply. Missing a
single document or window can cost a whole year of support.

[Add 2-3 lines from your own experience here: a junior, cousin or neighbour who missed or struggled with a scheme.
Real stories score better than statistics. If you quote a number, cite its source.]

## Who it is for

- Students from low and middle-income families, especially first-generation college students
- Families in Maharashtra and across India who are more comfortable in Hindi or Marathi than English
- College helpdesks and teachers who answer the same "what scholarship can I get?" questions every year

## How it works

1. The user picks a language (English, Hindi or Marathi) and answers about ten simple questions: age, category,
   state, family income, level of study, course type, marks, and a few optional ones.
2. A rule-based eligibility engine on AWS Lambda checks the answers against a curated dataset of central and
   Maharashtra schemes. Each scheme shows why it matched. If something is missing, it is shown as "Add details to confirm"
   rather than being silently dropped.
3. Results come back translated by Amazon Translate: benefit, documents needed, how to apply, deadline note and the
   official link.
4. The user can listen to the result read aloud, share it on WhatsApp, or add a calendar reminder for the application date.

## Why it is different

- **Eligibility, not search.** Users do not browse a list; they get only schemes they appear to qualify for.
- **Honest by design.** Every card tells the user what to double-check on the official portal.
- **Built for Bharat.** Hindi and Marathi, read-aloud for low-literacy users, WhatsApp sharing, light enough for a basic phone.
- **Private.** No sign-up and no personal data stored. Only two anonymous counters are kept.

## Impact

- Saves families hours of reading across multiple portals and reduces rejected or missed applications.
- Gives a clear document checklist before a student reaches the college counter.
- Can be used by a college helpdesk to serve many students from one link.

**How we will measure it:** the live counter shows eligibility checks run. [Add your own pilot numbers here, for example
"X students from [college] tried it and found Y schemes they had not heard of". Only include numbers you actually collected.]

## Roadmap

- Expand to 100+ verified schemes and more states
- Describe yourself in your own words (voice or text) using Amazon Bedrock to fill the form
- Deadline reminders by SMS/email using Amazon SNS / SES
- WhatsApp chatbot front end using the same API
