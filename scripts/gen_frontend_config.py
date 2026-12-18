"""Write frontend/src/aws-config.json from the deployed stack outputs (public identifiers only)."""
import json, os
here = os.path.dirname(__file__)
out = {o["OutputKey"]: o["OutputValue"] for o in json.load(open(os.path.join(here, ".outputs.json")))}
cfg = {"apiUrl": out["ApiUrl"], "region": out["Region"], "userPoolId": out["UserPoolId"],
       "userPoolClientId": out["UserPoolClientId"]}
json.dump(cfg, open(os.path.join(here, "..", "frontend", "src", "aws-config.json"), "w"), indent=2)
print(cfg)
