"""Controlled experiment on the disposable probe only; no changes to either release build."""
from pathlib import Path

path = Path("src/arachne/SkeletalTrapezoidation.cpp")
src = path.read_text()
marker = "    while (! unprocessed_quad_starts.empty())"
selection = "        edge_t* poly_domain_start = *unprocessed_quad_starts.begin();"
assert src.count(marker) == src.count(selection) == 1
src = src.replace(marker, """    auto candidate = graph_.edges_.rbegin();
    const bool ordered = std::getenv("STABLE_START") != nullptr;
""" + marker)
src = src.replace(selection, selection + """
        if (ordered)
        {
            while (candidate != graph_.edges_.rend() && ! unprocessed_quad_starts.contains(&*candidate))
            {
                ++candidate;
            }
            if (candidate == graph_.edges_.rend()) std::abort();
            poly_domain_start = &*candidate;
        }""")
path.write_text(src)
