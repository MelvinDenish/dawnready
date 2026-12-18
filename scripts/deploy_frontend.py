"""Build the frontend and deploy it to AWS Amplify Hosting (manual zip deployment, no Git connection).
Usage: python scripts/deploy_frontend.py [--skip-build]"""
import io, json, os, subprocess, sys, time, urllib.request, zipfile
import boto3

REGION, APP_NAME, BRANCH = "ap-south-1", "dawnready", "main"
ROOT = os.path.join(os.path.dirname(__file__), "..")
FE = os.path.join(ROOT, "frontend")
amp = boto3.client("amplify", region_name=REGION)

SPA_RULE = {"source": "</^[^.]+$|\\.(?!(css|gif|ico|jpg|jpeg|js|png|txt|svg|woff|woff2|ttf|map|json|webp|mp3|ics)$)([^.]+$)/>",
            "target": "/index.html", "status": "200"}

app = next((a for a in amp.list_apps()["apps"] if a["name"] == APP_NAME), None)
if not app:
    app = amp.create_app(name=APP_NAME, platform="WEB", customRules=[SPA_RULE],
                         description="DawnReady — readiness decisions for dawn outdoor events")["app"]
    print("created app", app["appId"])
app_id = app["appId"]
try:
    amp.get_branch(appId=app_id, branchName=BRANCH)
except amp.exceptions.NotFoundException:
    amp.create_branch(appId=app_id, branchName=BRANCH, stage="PRODUCTION")
url = f"https://{BRANCH}.{app['defaultDomain']}"

if "--skip-build" not in sys.argv:
    subprocess.run("npm run build", cwd=FE, shell=True, check=True)

buf = io.BytesIO()
dist = os.path.join(FE, "dist")
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(dist):
        for f in files:
            full = os.path.join(root, f)
            z.write(full, os.path.relpath(full, dist).replace(os.sep, "/"))
for j in amp.list_jobs(appId=app_id, branchName=BRANCH, maxResults=3)["jobSummaries"]:
    if j["status"] in ("PENDING", "PROVISIONING", "RUNNING"):  # a previous upload died mid-way
        amp.stop_job(appId=app_id, branchName=BRANCH, jobId=j["jobId"])
        time.sleep(3)
dep = amp.create_deployment(appId=app_id, branchName=BRANCH)
req = urllib.request.Request(dep["zipUploadUrl"], data=buf.getvalue(), method="PUT",
                             headers={"Content-Type": "application/zip"})
for attempt in range(3):
    try:
        urllib.request.urlopen(req, timeout=120).read()
        break
    except Exception as e:  # noqa: BLE001 — flaky home networks
        if attempt == 2:
            raise
        print("upload retry", e)
        time.sleep(4)
job = amp.start_deployment(appId=app_id, branchName=BRANCH, jobId=dep["jobId"])["jobSummary"]
for _ in range(60):
    st = amp.get_job(appId=app_id, branchName=BRANCH, jobId=job["jobId"])["job"]["summary"]["status"]
    if st in ("SUCCEED", "FAILED", "CANCELLED"):
        break
    time.sleep(3)
print("deployment", st, url)
json.dump({"appId": app_id, "url": url}, open(os.path.join(ROOT, "scripts", ".amplify.json"), "w"))
