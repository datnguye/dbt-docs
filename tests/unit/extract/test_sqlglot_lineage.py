from dbdocs.extract._sqlglot_lineage import lineage

SCHEMA = {"x": {"a": "INT"}, "y": {"a": "INT"}}


def _leaves(node):
    return (
        [node]
        if not node.downstream
        else [leaf for child in node.downstream for leaf in _leaves(child)]
    )


def test_lineage_follows_every_branch_of_a_union():
    root = lineage("a", "SELECT a FROM x UNION ALL SELECT a FROM y", schema=SCHEMA)

    assert sorted(leaf.name for leaf in _leaves(root)) == ["x.a", "y.a"]
