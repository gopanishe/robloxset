import re


def dependencies(folder, requested, project):
    """Static imports used by the pinned LihFolk modules, without executing Luau."""
    modules = {p.stem: p for p in folder.glob("*/*.luau")}
    seen = set()

    def visit(name, stack):
        if name in stack:
            raise ValueError("Cycle: " + " → ".join(stack + [name]))
        if name in seen:
            return
        if name not in modules:
            raise ValueError("Missing: " + " → ".join(stack + [name]))
        path = modules[name]
        children = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("--") or "require(" not in line:
                continue
            match = re.search(
                r"""require\((?:script\.Parent|Shared|ReplicatedStorage)((?:(?:\.\w+)|(?::WaitForChild\(["']\w+["']\)))+)\)""",
                line,
            )
            if not match:
                print("Проверь вручную", path, line.strip())
                continue
            children.append(re.findall(r"\w+", match[1])[-1])
        for child in children:
            visit(child, stack + [name])
        seen.add(name)
        print(path.relative_to(folder), "→", ", ".join(children) or "—")
        for f in project.rglob(name + ".*"):
            if f.suffix in (".lua", ".luau"):
                print("Сверь существующий модуль", f)

    for name in requested:
        visit(name, [])
    return seen
