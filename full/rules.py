"""五套文献研究题分别评分。只判最终输出，不判解释或推理。"""
import json
import re
import unicodedata

TASKS = ("practice", "classics", "formulas", "diagnosis", "knowledge")
FIELDS = dict(practice="方名", classics="答案", formulas="方名", diagnosis="诊断", knowledge="答案")


def require(test, reason):
    if not test:
        raise ValueError(reason)


def unique_fields(pairs):
    data = {}
    for key, value in pairs:
        require(key not in data, "JSON 对象包含重复字段")
        data[key] = value
    return data


def bad_constant(value):
    raise ValueError("非法 JSON 数值 " + value)


def read_json(value):
    return json.loads(value, object_pairs_hook=unique_fields, parse_constant=bad_constant)


def records(raw):
    for line_no, line in enumerate(raw.decode("utf-8-sig").splitlines(), start=1):
        if line.strip():
            try:
                row = read_json(line)
                require(type(row) is dict, "每行须为 JSON 对象")
            except ValueError as exc:
                raise ValueError(f"第 {line_no} 行格式错误，{exc}") from exc
            yield row


def normalize(value):
    require(type(value) is str and 0 < len(value) <= 180, "须为单个非空字符串")
    name = unicodedata.normalize("NFKC", value).casefold().strip()
    require(name and not re.search(r"[\x00-\x1f\u200b\ufeff]", name), "含非法控制符")
    return re.sub(r"\s+", "", re.sub(r"[‐‑‒–—－−]", "-", name))


def modern(task, answer, key):
    """同时返回原名逐字匹配和登记同名匹配。"""
    target = key["answer"]
    if task == "formulas":
        require(type(answer) is list and 1 <= len(answer) <= 8, "须交名称数组")
        aliases = {}
        for name in target:
            for term in [name, *key["aliases"].get(name, [])]:
                token = normalize(term)
                require(aliases.setdefault(token, name) == name, "异名重复指向")
        labels = [normalize(x) for x in answer]
        resolved = [aliases.get(x) for x in labels]
        known = [r for r in resolved if r is not None]
        require(len(set(labels)) == len(labels) and len(set(known)) == len(known), "重复名称")
        return sorted(answer) == sorted(target), set(resolved) == set(target)
    token = normalize(answer)
    if key.get("kind") == "部位" and re.fullmatch(r"c\d{2}\.\d", token):
        token = token.replace(".", "")
    allowed = {normalize(x) for x in [target, *key["aliases"]]}
    return answer == target, token in allowed


def canonical_set(names, table):
    return frozenset(table.get(name, name) for name in names)


def practice(text, target, table):
    """只判完整最终方名集合。一个对象包含多解、额外说明、重复名字等均无效。"""
    result = dict(status="invalid", literal=0, exact=0, modified_joint=None)
    known = target["form"] in {"original", "modified", "combined_modified", "combined_original"}
    if known:
        result["modified_joint"] = 0
    try:
        require(type(text) is str and len(text) <= 2048, "作答格式")
        value = read_json(text)
        require(type(value) is dict, "需要对象")
        if set(value) == {"弃答"} and value["弃答"] is True:
            result["status"] = "abstain"
            return result
        require(set(value) in ({"方名"}, {"方名","加减"}), "字段错误")
        require("加减" not in value or type(value["加减"]) is bool, "加减必须是布尔值")
        names = value["方名"]
        require(type(names) is list and 1 <= len(names) <= 8, "方名为非空数组")
        for name in names:
            require(type(name) is str and re.fullmatch(r"[\u3400-\u9fff]{2,28}",name), "名称格式")
        # 仅应用该案原文支持的简称和成药合名，不允许通过重复列名猜多种解。
        local = target.get("local_aliases", {})
        compound = target.get("compound_labels", {})
        expanded = []
        for name in names:
            if name in local:
                key = local[name]
            else:
                key = local.get(table.get(name, name), name)
            expanded.extend(compound.get(key, [key]))
        canonical = canonical_set(expanded, table)
        require(len(canonical)==len(expanded), "同一方重复")
        result["status"] = "answered"
        result["literal"] = int(set(names)==set(target["answer"]))
        result["exact"] = int(canonical==canonical_set(target["answer"],table))
        if known:
            expected = target["form"] in {"modified","combined_modified"}
            result["modified_joint"] = int(result["exact"] and value.get("加减") is expected)
    except (ValueError, TypeError, RecursionError, OverflowError) as exc:
        result["reason"] = type(exc).__name__ if isinstance(exc, (RecursionError,OverflowError)) else str(exc)[:150]
    return result


def norm(value):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", value))


def classics(raw,answer):
    result=dict(status="invalid",exact=0,literal=0)
    try:
        require(type(raw) is str and len(raw)<=2048,"作答过长或类型不符")
        obj=read_json(raw)
        require(type(obj) is dict,"应为对象")
        if set(obj)=={"弃答"} and obj["弃答"] is True:
            result["status"]="abstain"
            return result
        require(set(obj)=={"答案"},"字段错误")
        values=obj["答案"]
        require(type(values) is list and 1<=len(values)<=12,"需要非空数组")
        require(all(type(x) is str and 0<len(norm(x))<=80 for x in values),"每项为非空字符串")
        result["status"]="answered"
        result["literal"]=int(values==[part[0] for part in answer])
        result["exact"]=int(len(values)==len(answer) and all(
            norm(v) in {norm(choice) for choice in accepted} for v,accepted in zip(values,answer)))
    except (ValueError,TypeError,RecursionError,OverflowError):
        pass
    return result


def render(task, answer, modified=None):
    if answer is None:
        return '{"弃答":true}'
    result = {FIELDS[task]: answer}
    if modified is not None:
        require(task == "practice" and type(modified) is bool, "加减字段限经方布尔值")
        result["加减"] = modified
    return json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def grade(task, raw, key, aliases):
    """保留研究版的字面、规范命中和主动弃答定义。"""
    if task == "practice":
        return practice(raw, key, aliases)
    if task == "classics":
        return classics(raw, key["accepted"])
    result = dict(status="invalid", exact=0, literal=0)
    if type(raw) is not str or not 0 < len(raw) <= 2048:
        return result
    try:
        value = read_json(raw)
        require(type(value) is dict, "需要 JSON 对象")
        if set(value) == {"弃答"} and value["弃答"] is True:
            result["status"] = "abstain"
        else:
            require(set(value) == {FIELDS[task]}, "字段不符")
            literal, matched = modern(task, value[FIELDS[task]], key)
            result.update(status="answered", exact=int(matched), literal=int(literal))
    except (ValueError, TypeError, KeyError, RecursionError, OverflowError):
        pass
    return result
