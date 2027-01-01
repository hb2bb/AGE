"""Compile bounded GDScript pure functions to exhaustive integer tables. Never execute source."""
import ast
import operator
import re
from dataclasses import dataclass

if __package__:
    from . import systems
else:
    import systems


@dataclass(frozen=True)
class Hook:
    first: str
    second: str
    xmax: int
    ymax: int
    limit: int
    meaning: str


HOOKS = {
    "impact": Hook("power","chain",5,8,12,"弹射冲击伤害，power 为发射力度，chain 为已击碎数量"),
    "bonus": Hook("chain","remaining",8,12,100,"每次击碎额外分，chain 含本次，remaining 为剩余弹数"),
    "punch": Hook("grade","combo",3,3,20,"命中附加伤害，grade 为精准度，combo 为连招长度，反击为 0"),
    "reward": Hook("index","boost",32,1,20,"每次计分的额外分，index 从 1 开始，boost 为双倍状态标记"),
}
ALLOWED = {"sling":["impact","bonus"],"rhythm-boxing":["punch"],
           "arena":["reward"],"lane-flight":["reward"],"grid":["reward"]}
OPS = {ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul}
CMP = {ast.Lt:operator.lt,ast.LtE:operator.le,ast.Gt:operator.gt,ast.GtE:operator.ge,
       ast.Eq:operator.eq,ast.NotEq:operator.ne}


def signature(name):
    h=HOOKS[name]
    return f"static func {name}({h.first}: int, {h.second}: int) -> int:"


def contract(template):
    return [{ "declaration":signature(name),"description":h.meaning,
              "bounds":{h.first:[0,h.xmax],h.second:[0,h.ymax],"return":[0,h.limit]}}
            for name in ALLOWED[template] for h in [HOOKS[name]]]


def compile_expression(text,variables):
    if len(text)>240 or not re.fullmatch(r"[a-z0-9_ ()+*<>=!,-]+",text) or "**" in text:
        raise ValueError("表达式只允许整数、入参、加减乘、比较、mini、maxi 与条件表达式")
    try:
        tree=ast.parse(text,mode="eval").body
    except (SyntaxError,RecursionError,ValueError):
        raise ValueError("无效表达式") from None
    if sum(1 for _ in ast.walk(tree))>64:
        raise ValueError("表达式过长")

    def translate(node):
        if isinstance(node,ast.Constant) and type(node.value) is int and 0<=node.value<=1000:
            if str(node.value)!=ast.get_source_segment(text,node):
                raise ValueError("请使用普通十进制整数")
            return lambda env:node.value
        if isinstance(node,ast.Name) and node.id in variables:
            return lambda env:env[node.id]
        if isinstance(node,ast.BinOp) and type(node.op) in OPS:
            left,right=translate(node.left),translate(node.right)
            op=OPS[type(node.op)]
            def calc(env):
                value=op(left(env),right(env))
                if abs(value)>1_000_000:
                    raise ValueError("中间结果超出 ±1000000")
                return value
            return calc
        if (isinstance(node,ast.Call) and isinstance(node.func,ast.Name)
                and node.func.id in ("mini","maxi") and len(node.args)==2 and not node.keywords):
            fn=min if node.func.id=="mini" else max
            left,right=map(translate,node.args)
            return lambda env:fn(left(env),right(env))
        if isinstance(node,ast.IfExp) and isinstance(node.test,ast.Compare):
            test=node.test
            if len(test.ops)==1 and type(test.ops[0]) in CMP:
                op=CMP[type(test.ops[0])]
                a,b=translate(test.left),translate(test.comparators[0])
                yes,no=translate(node.body),translate(node.orelse)
                return lambda env:yes(env) if op(a(env),b(env)) else no(env)
        raise ValueError("不允许访问外部状态、未声明变量或未登记的运算")
    return translate(tree)


def compile_bundle(template,source):
    if not isinstance(source,str) or not 1<=len(source.encode("utf-8"))<=4096:
        raise ValueError("gameplay.gd 必须为 1 至 4096 字节的 UTF-8 文本")
    lines=source.replace("\r\n","\n").split("\n")
    for line_no,line in enumerate(lines,1):
        if len(line)>256 or "\r" in line:
            raise ValueError(f"gameplay.gd:{line_no} 每行最多 256 字符，使用 LF 或 CRLF")
    plan=systems.compile_systems(template,lines,compile_expression)
    pending=None
    result={}
    def fail(msg):
        raise ValueError(f"gameplay.gd:{line_no} {msg}")
    for line_no,line in enumerate(lines,1):
        if line_no==1:
            if line!="extends RefCounted":
                fail("首行必须是 extends RefCounted")
            continue
        if not line.strip() or line.startswith("#"):
            continue
        if pending is None:
            pending=next((k for k in ALLOWED[template] if line==signature(k)),None)
            if not pending:
                fail("函数未登记或签名错误，可用 "+" / ".join(map(signature,ALLOWED[template])))
            if pending in result:
                fail("函数重复定义")
            continue
        if not line.startswith("\treturn "):
            fail("函数体只允许一个 Tab 缩进的 return 表达式")
        h=HOOKS[pending]
        table=[]
        try:
            fn=compile_expression(line[8:].strip(),(h.first,h.second))
            for x in range(h.xmax+1):
                row=[]
                for y in range(h.ymax+1):
                    value=fn({h.first:x,h.second:y})
                    if not 0<=value<=h.limit:
                        raise ValueError(f"{pending}({x}, {y}) = {value}，输出应在 0..{h.limit}")
                    row.append(value)
                table.append(row)
        except ValueError as exc:
            fail(str(exc))
        result[pending]=table
        pending=None
    if pending or not (result or plan):
        fail("缺少返回表达式或已登记函数")
    return result,plan


def compile_program(template,source):
    return compile_bundle(template,source)[0]


def runtime(game):
    if game["template"]=="agent":
        if __package__:
            from . import content
        else:
            import content
        return {**content.expanded(game),"media":content.compile_media(game)}
    if "script" not in game:
        return game
    out=game.copy()
    out["tables"],plan=compile_bundle(game["template"],out.pop("script"))
    if plan:
        out["agent_systems"]=plan
    return out
