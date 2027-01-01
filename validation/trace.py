"""Instrument only the temporary CI checkout after both regular builds."""
from pathlib import Path

path = Path('src/arachne/SkeletalTrapezoidation.cpp')
src = path.read_text()
anchor = '    std::vector<edge_t*> chain;'
loop = '            for (edge_t* part : chain)'
assert src.count(anchor) == src.count(loop) == 1
src = src.replace(anchor, '''    const char* mode = std::getenv("FILTER_TRACE");
    if (!mode || *mode == '0') return;
    if (*mode == '5') max_length = 5;
    if (*mode == 'A') max_length = 10;
    if (*mode == 'W' && static_cast<int>(section_type_) != 1) return;
    if (*mode == 'S' && static_cast<int>(section_type_) != 3) return;
''' + anchor)
src = src.replace(loop, '''            if (mode[0] == 'T' || mode[0] == 'D')
            {
                long long distance = 0;
                for (const auto* part : chain)
                    distance += types::geometry::vSize(part->from_->p_ - part->to_->p_);
                std::fprintf(stderr, "FILTER2265 %d %d %zu %lld %lld %lld %lld %lld\\n",
                    layer_idx_, int(section_type_), chain.size(), distance,
                    (long long)chain.front()->from_->p_.X, (long long)chain.front()->from_->p_.Y,
                    (long long)chain.back()->to_->p_.X, (long long)chain.back()->to_->p_.Y);
                if (*mode == 'D') continue;
            }
''' + loop)
path.write_text('#include <cstdio>\n#include <cstdlib>\n' + src)
