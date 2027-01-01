"""Compile event systems into bounded tables and an explicit acyclic schedule."""
import itertools
import math
import re

# Inclusive input/output bounds. State variables are authored by the game.
STANDARD = {"hp":15,"score":15,"guarded":1}
EFFECTS = {"guard":10,"double_score":10}
PHASES = {
    "grid": {**dict.fromkeys(("move","collect","hurt","block","contact","used"),EFFECTS),
             "skill":{"dash":3,"pulse":3,"guard":10}},
    "lane-flight": dict.fromkeys(("move","contact","collect","hurt","block"),EFFECTS),
    "arena": {**dict.fromkeys(("kill","hurt","block","contact","cast","shot"),EFFECTS),
              "volley":{"extra_damage":8}},
    "rhythm-boxing": {**dict.fromkeys(("hit","evade","hurt","counter","uppercut","hook"),{}),
                      "strike":{"extra_damage":10}},
    "sling": {"launch":{}, "break":{}, "impact":{"extra_damage":8}},
}
ACTORS = {"grid":"hero","lane-flight":"ship","arena":"hero","rhythm-boxing":"player","sling":"launcher"}
STATE = re.compile(r"state_[a-z][a-z0-9_]{0,11}")
HEADER = re.compile(r"# @system ([a-z_]+) -> ([a-z_][a-z0-9_]*)")
DECL = re.compile(r"static func (sys_[a-z][a-z0-9_]{0,19})\((.*)\) -> int:")


def inputs(template,phase):
    if template=="sling":
        return {"remaining":12,"broken":8,**({"power":5} if phase!="break" else {})}
    if template=="rhythm-boxing":
        return {"hp":15,"grade":3}
    if template=="lane-flight":
        return {**STANDARD,"lane":2}
    if template=="grid":
        return {**STANDARD,"row":8,"col":6}
    return STANDARD


def contract(template):
    return {"actor":ACTORS[template],"state":"state_[a-z][a-z0-9_]{0,11} = 0..8",
            "limits":{"systems":8,"state_fields":4,"arguments":3,"combinations":4096},
            "phases":{k:{"reads":inputs(template,k),"writes":v} for k,v in PHASES[template].items()}}


def error(line,message):
    raise ValueError(f"gameplay.gd:{line} {message}")


def compile_systems(template,lines,expression):
    """Extract annotated functions, retaining line numbers for ordinary hooks."""
    phases=PHASES[template]
    groups={}
    names=set()
    fields=set()
    remaining=4096
    for i,line in enumerate(lines):
        if not line.lstrip().startswith("# @system"):
            continue
        desc=HEADER.fullmatch(line)
        if not desc or i+2>=len(lines):
            error(i+1,"系统格式为 # @system 阶段 -> 输出，随后是函数声明和返回值")
        phase,write=desc.groups()
        if phase not in phases:
            error(i+1,f"{template} 未开放阶段 {phase}")
        if STATE.fullmatch(write):
            fields.add(write)
            limit=8
        elif write in phases[phase]:
            limit=phases[phase][write]
        else:
            error(i+1,f"{phase} 禁止写入 {write}")
        decl=DECL.fullmatch(lines[i+1])
        if not decl or not lines[i+2].startswith("\treturn "):
            error(i+2,"需要 static func sys_名称(参数: int) -> int: 及单行 Tab 缩进的 return")
        name,signature=decl.groups()
        if name in names:
            error(i+2,f"重复系统 {name}")
        names.add(name)
        if len(names)>8 or len(fields)>4:
            error(i+1,"每局最多 8 个系统和 4 个状态字段")
        group=groups.setdefault(phase,{})
        if write in group:
            error(i+1,f"{phase} 阶段的 {write} 已由 {group[write]['name']} 写入")
        args=signature.split(", ") if signature else []
        if len(args)>3 or any(not re.fullmatch("[a-z][a-z0-9_]*: int",arg) for arg in args):
            error(i+2,"只允许 0 到 3 个 int 形参，用逗号和空格分隔")
        reads=[arg[:-5] for arg in args]
        if len(reads)!=len(set(reads)):
            error(i+2,"重复形参")
        bounds=inputs(template,phase)
        sizes=[]
        for key in reads:
            if key in bounds:
                sizes.append(bounds[key]+1)
            elif STATE.fullmatch(key):
                sizes.append(9)
            else:
                error(i+2,f"{phase} 禁止读取 {key}")
        remaining-=math.prod(sizes)
        if remaining<0:
            error(i+2,"系统输入组合总数超过 4096，请减少参数")
        values=[]
        try:
            fn=expression(lines[i+2][8:].strip(),reads)
            for params in itertools.product(*(range(n) for n in sizes)):
                val=fn(dict(zip(reads,params)))
                if not 0<=val<=limit:
                    raise ValueError(f"{name}{params} = {val}，{write} 应在 0..{limit}")
                values.append(val)
        except ValueError as exc:
            error(i+3,str(exc))
        group[write]=dict(name=name,phase=phase,reads=reads,write=write,sizes=sizes,values=values,line=i+1)
        lines[i:i+3]=["","",""]
    schedule={}
    for phase,writers in groups.items():
        ordered=[]
        for system in writers.values():
            for key in system["reads"]:
                if STATE.fullmatch(key) and key not in fields:
                    error(system["line"]+1,f"{key} 没有声明写入方")
        waiting=dict(writers)
        while waiting:
            for key,system in waiting.items():
                # A writer reading its own field sees its value on phase entry.
                if not ((set(system["reads"])-{key}) & waiting.keys()):
                    ordered.append(system)
                    del waiting[key]
                    break
            else:
                error(next(iter(waiting.values()))["line"],f"{phase} 存在循环依赖 "+", ".join(waiting))
        schedule[phase]=ordered
    if not schedule:
        return {}
    return dict(actor=ACTORS[template],fields=sorted(fields),phases=schedule)


def validate(game,plan):
    if game["template"]!="grid":
        return
    phases=plan.get("phases",{})
    custom=game.get("skill",{}).get("type")=="system"
    if custom!=("skill" in phases) or ("used" in phases and not custom):
        raise ValueError("grid 的 skill / used 系统需要与 skill.type = system 配套")
    if custom:
        effects={s["write"] for s in phases["skill"]}
        if not effects or not effects<={"dash","guard","pulse"}:
            raise ValueError("skill 仅可写 dash、guard 或 pulse，消耗状态请放在 used 阶段")
        if "dash" in effects and "pulse" in effects:
            raise ValueError("冲刺和清场不能在同次技能中并用")
    if any(t["event"]=="dash" for t in game.get("objectives",[])):
        if not custom or "dash" not in effects:
            raise ValueError("冲刺目标必须注册 dash 输出")


def manifest(plan):
    return [{k:v for k,v in s.items() if k not in ("values","sizes")} | {"cases":len(s["values"])}
            for rows in plan.get("phases",{}).values() for s in rows]
