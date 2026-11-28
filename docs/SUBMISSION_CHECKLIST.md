# Submission Checklist (deadline: 30 Nov 2026, 11:59 PM IST)

Only the **Team Leader** can submit.

## By 27 Nov
- [ ] Create AWS Builder Center profile and note your **alias**
- [ ] Verify student status (SheerID) on AWS Builder Center (all team members)
- [ ] Register at techfest.org and note the **Team ID**
- [ ] Create AWS account; add a **budget alert**

## By 28 Nov: build and deploy
- [ ] Install AWS CLI + SAM CLI; run `aws configure`
- [ ] `./deploy.sh` and copy the printed Live URL
- [ ] Open `<URL>/api/health`; test the form in all 3 languages on a phone
- [ ] Confirm Hindi/Marathi results appear (proves Translate works in your account)
- [ ] **Verify every scheme in `backend/schemes.json` against its official portal**; fix rules, links and notes; update `_meta.last_reviewed`
- [ ] Add more schemes if time allows (target 40+); run `python3 -m unittest discover -s tests`
- [ ] Redeploy after any change (`./deploy.sh`)

## By 29 Nov: documents and video
- [ ] Fill in the [brackets] in `docs/IDEA_BRIEF.md` (your real story, any real pilot numbers)
- [ ] Record the demo video (under 3 minutes) using `docs/DEMO_VIDEO_SCRIPT.md`
- [ ] Push the code to a **public GitHub repo** (see below)

## 30 Nov: submit
Create ONE Google Drive folder containing:
- [ ] Idea Brief (from `docs/IDEA_BRIEF.md`, as PDF or Google Doc)
- [ ] Build Summary (from `docs/BUILD_SUMMARY.md`)
- [ ] A text file with the **live prototype URL**
- [ ] A text file with the **GitHub repo link**
- [ ] The demo video
- [ ] Folder sharing set to "Anyone with the link can view"

Then paste the folder link into the **Submission Link** field on the Techfest website, together with your Builder Center alias.

## Keep it alive until Demo Day (17 Dec)
- [ ] Do not delete the stack. Check the URL weekly.
- [ ] Keep the AWS budget alert on.

## Push to GitHub
```bash
cd scheme-saathi
git init && git add . && git commit -m "Scheme Saathi"
git branch -M main
git remote add origin https://github.com/<you>/scheme-saathi.git
git push -u origin main
```
