"""Tail recent CloudWatch logs for a DawnReady Lambda. Usage: python scripts/logs.py api [minutes] [lines]"""
import sys, time, boto3
fn = f"dawnready-{sys.argv[1]}"; minutes = int(sys.argv[2]) if len(sys.argv) > 2 else 10
lines = int(sys.argv[3]) if len(sys.argv) > 3 else 60
logs = boto3.client("logs", region_name="ap-south-1")
ev = logs.filter_log_events(logGroupName=f"/aws/lambda/{fn}", startTime=int((time.time() - minutes * 60) * 1000))["events"]
for e in ev[-lines:]:
    print(e["message"].rstrip())
