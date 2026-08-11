from pathlib import Path
import hashlib,json,os,subprocess,time
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/"configs/frozen_release/router_agent_v1";REPORT=ROOT/"reports/stage_3_10_1_freeze"
FILES=["data/self_play/v9/stage_3_9_4_formal_r4/candidate_skill_v1.0.1.json","src/router/auto_skill_router.py","data/self_play/v9/stage_3_10_router_auto/router_contract.json","data/self_play/v9/stage_3_10_router_auto/router_auto_snapshot.json","prompts/sandbox_agent_system.txt","src/sandbox_agent.py"]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    OUT.mkdir(parents=True,exist_ok=True);REPORT.mkdir(parents=True,exist_ok=True)
    try:commit=os.getenv("FROZEN_GIT_COMMIT") or subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    except Exception:commit="unavailable"
    m={"release_id":"router-agent-v1","status":"FROZEN_FOR_PLATFORM_INTEGRATION","frozen_at":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"git_baseline_commit":commit,"files":[{"path":f,"sha256":sha(ROOT/f)} for f in FILES],"allowed_changes":["HTML/CSS","display_copy","development_demo_cases","non_algorithmic_error_messages"],"forbidden_changes":["Auto-Skill content","router rules or priority","classification boundary","formal test labels","acceptance gates"],"formal_test_read":False,"rollback_target":"Auto-Best-no-skill"};(OUT/"freeze_manifest.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf8");(REPORT/"FREEZE_REPORT.md").write_text("# Router与Agent冻结报告\n\n```json\n"+json.dumps(m,ensure_ascii=False,indent=2)+"\n```\n",encoding="utf8");print(json.dumps(m,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
