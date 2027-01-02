"""AA BG-Sync Select v05 — mechanical core, no LLM.
Fixes verified in v04:
- Self-stagnation actually changes top choice (demotion is primary, stagnation
  records do not generate candidates)
- Resolution work history is per-proposition; cross-proposition transfer only
  when a held relation explicitly allows it
- Each collision has its own address (kind:pid:detail-hash); resolving one
  does not resolve another
- Candidate ids use full hash
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Any
import hashlib, json
from datetime import datetime, timezone

def _h(s): return hashlib.sha256(s.encode()).hexdigest()

@dataclass
class InputMeta:
    proposition_id: str; target_set: frozenset[str]
    axes: tuple[str,...]=(); criterion_axes: tuple[str,...]=()
@dataclass
class OutputMeta:
    handled_set: frozenset[str]; used_axes: tuple[str,...]=()
    used_as_criterion: tuple[str,...]=(); conclusion_label: str=""
@dataclass
class Incident:
    kind: str; detail: str; proposition_id: str
    ts: str=field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    @property
    def tag(self): return f"{self.kind}:{self.proposition_id}:{_h(self.detail)}"
@dataclass
class Resolution:
    incident_tag: str; relation: str; observation_id: str=""; proposition_id: str=""
    ts: str=field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
@dataclass
class AddressState:
    held: dict[str,Any]=field(default_factory=dict)  # may hold transfer_relations: list[(from_pid,to_pid)]
    incidents: list[Incident]=field(default_factory=list)
    resolutions: list[Resolution]=field(default_factory=list)
    select_history: list[dict[str,Any]]=field(default_factory=list)
    unresolved_ids: list[str]=field(default_factory=list)
    difference_history: dict[str,list[str]]=field(default_factory=dict)
    rule_generation: int=0; demoted: set[str]=field(default_factory=set)

def detect_collisions(inp,out):
    pid=inp.proposition_id
    if out is None: return [Incident("empty_response","external response absent; core continues",pid)]
    hits=[]
    if out.handled_set!=inp.target_set:
        hits.append(Incident("set_mismatch",f"missing={sorted(inp.target_set-out.handled_set)} extra={sorted(out.handled_set-inp.target_set)}",pid))
    changed=[a for a in out.used_as_criterion if a in inp.criterion_axes]
    if changed: hits.append(Incident("criterion_slide",f"success condition changed by: {changed}",pid))
    return hits

def detect_stagnation(state,hits):
    prev={(i.kind,i.detail,i.proposition_id) for i in state.incidents}
    return [Incident("stagnant",f"repeat of {h.kind}: {h.detail}",h.proposition_id) for h in hits if (h.kind,h.detail,h.proposition_id) in prev]

def address_update(state,hits):
    state.incidents.extend(hits)
    for h in hits:
        if h.tag not in state.unresolved_ids: state.unresolved_ids.append(h.tag)
        state.difference_history.setdefault(f"{h.proposition_id}|{h.detail}",[]).append(h.kind)
    return state

def resolve(state,incident_tag,relation,observation_id="",proposition_id=""):
    state.resolutions.append(Resolution(incident_tag,relation,observation_id,proposition_id))
    if incident_tag in state.unresolved_ids: state.unresolved_ids.remove(incident_tag)

def generate_candidates(state):
    cands=[]
    for key,kinds in state.difference_history.items():
        pid=key.split("|",1)[0]
        if pid=="core": continue  # stagnation records generate no candidates
        cands.append({"id":"observe-difference:"+_h(key),"covers":sorted(set(kinds)),"proposition_id":pid,"source":"held-difference","key":key})
    cands+=[{"id":"restate-target-set","covers":["set_mismatch","empty_response"],"proposition_id":None,"source":"base","key":""},
            {"id":"separate-criterion","covers":["criterion_slide"],"proposition_id":None,"source":"base","key":""},
            {"id":"break-stagnation","covers":["stagnant"],"proposition_id":None,"source":"base","key":""}]
    return cands

def select_next(state, proposition_id=None):
    open_by_pid={}
    for i in state.incidents:
        if i.tag in state.unresolved_ids:
            open_by_pid.setdefault(i.proposition_id,set()).add(i.kind)
    if proposition_id: open_by_pid={k:v for k,v in open_by_pid.items() if k==proposition_id}
    open_kinds=set().union(*open_by_pid.values()) if open_by_pid else set()
    transfers=set(tuple(x) for x in state.held.get("transfer_relations",[]))
    def worked_for(obs_id,pid):
        n=0
        for r in state.resolutions:
            if r.observation_id!=obs_id: continue
            if pid is None or r.proposition_id==pid or (r.proposition_id,pid) in transfers: n+=1
        return n
    held_boost=set(state.held.get("preferred_observations",[]))
    scored=[]
    for obs in generate_candidates(state):
        if obs["id"] in state.demoted: continue  # exhausted choices stop selection
        if proposition_id and obs["proposition_id"] not in (None,proposition_id): continue
        kinds=open_by_pid.get(obs["proposition_id"],set()) if obs["proposition_id"] else open_kinds
        touch=kinds & set(obs["covers"])
        if not touch: continue
        # demotion is primary: a demoted choice cannot stay on top
        score=(0 if obs["id"] in state.demoted else 1, len(touch),
               worked_for(obs["id"],proposition_id or obs["proposition_id"]),
               1 if obs["id"] in held_boost else 0)
        scored.append((score,obs["id"],sorted(touch),obs["source"],obs["proposition_id"]))
    scored.sort(key=lambda x:(-x[0][0],-x[0][1],-x[0][2],-x[0][3],x[1]))
    chosen=[s[1] for s in scored]
    prev=[h for h in state.select_history if h.get("proposition_id")==proposition_id]
    self_stagnant=bool(prev and prev[-1]["selected"]==chosen and chosen and open_kinds)
    if self_stagnant:
        state.demoted.add(chosen[0]); state.rule_generation+=1
        state.incidents.append(Incident("select_stagnant",f"demoted {chosen[0]}; generation {state.rule_generation}","core"))
        return select_next(state,proposition_id)
    state.select_history.append({"ts":datetime.now(timezone.utc).isoformat(),"proposition_id":proposition_id,
        "open_by_pid":{k:sorted(v) for k,v in open_by_pid.items()},"selected":chosen,
        "rule_generation":state.rule_generation,
        "detail":[{"id":s[1],"touches":s[2],"source":s[3],"proposition_id":s[4]} for s in scored]})
    return chosen

def run_turn(state,inp,out):
    hits=detect_collisions(inp,out); hits.extend(detect_stagnation(state,hits))
    address_update(state,hits); selected=select_next(state,inp.proposition_id)
    return {"status":"PASS" if not hits else "COLLISION","proposition_id":inp.proposition_id,
        "incidents":[asdict(h)|{"tag":h.tag} for h in hits],
        "unresolved":list(state.unresolved_ids),"selected":selected,"rule_generation":state.rule_generation}

def demo():
    # 1) self-stagnation changes top choice
    s=AddressState(); inp=InputMeta("A",frozenset({"x","y"}))
    bad=OutputMeta(frozenset({"x"}))
    tops=[]
    for _ in range(5):
        r=run_turn(s,inp,bad); tops.append(r["selected"][0] if r["selected"] else None)
    print("tops:",tops,"generation:",s.rule_generation,"candidates:",len(r["selected"]))
    # 2) cross-proposition transfer only with held relation
    s2=AddressState(); resolve(s2,"t","done","restate-target-set","A")
    run_turn(s2,InputMeta("B",frozenset({"x","y"})),OutputMeta(frozenset({"x"})))
    print("B top without transfer:",s2.select_history[-1]["selected"][0])
    s3=AddressState(held={"transfer_relations":[("A","B")]})
    resolve(s3,"t","done","restate-target-set","A")
    run_turn(s3,InputMeta("B",frozenset({"x","y"})),OutputMeta(frozenset({"x"})))
    print("B top with transfer:",s3.select_history[-1]["selected"][0])
    # 3) individual collision addresses
    s4=AddressState()
    run_turn(s4,InputMeta("A",frozenset({"x","y"})),OutputMeta(frozenset({"x"})))
    run_turn(s4,InputMeta("A",frozenset({"x","z"})),OutputMeta(frozenset({"x"})))
    tags=list(s4.unresolved_ids); resolve(s4,tags[0],"one resolved")
    print("collisions:",len(tags),"remaining unresolved:",len(s4.unresolved_ids))

if __name__=="__main__": demo()
