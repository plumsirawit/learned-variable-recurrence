// Exact sparse set intersection. Keys are dense IDs assigned to candidate features.
// Unknown query features count towards the denominator but cannot intersect.
#include <algorithm>
#include <cstdint>
#include <vector>
using Id = uint32_t;
using Wide = uint64_t;

namespace {
std::vector<std::vector<Id>> postings, rows;
std::vector<Id> counts, touched;
std::vector<bool> present;
}

extern "C" void start_index(Id keys) {
  postings.assign(keys, {});
  present.assign(keys, false);
  rows.clear();
  counts.clear();
  touched.clear();
}

extern "C" int add_row(const Id *keys, Id size) {
  for (Id j = 0; j < size; ++j) {
    if (keys[j] >= postings.size() || (j && keys[j] <= keys[j-1])) return -1;
    postings[keys[j]].push_back(rows.size());
  }
  rows.emplace_back(keys, keys + size);
  counts.push_back(0);
  return 0;
}

// 'out' holds (row, flags) pairs for at most the number of candidate rows.
// For the audit, recompute by scanning every sampled candidate feature directly.
extern "C" int lookup(const Id *keys, Id known, Id size, Id threshold,
                      Id *out, Id capacity, const Id *audit, Id sample) {
  if (capacity != rows.size() || known > size || (threshold != 70 && threshold != 75)) return -1;
  touched.clear();
  for (Id k = 0; k < known; ++k) {
    Id key = keys[k];
    if (key >= postings.size() || present[key]) return -1;
    present[key] = true;
    for (Id i : postings[key]) {
      if (!counts[i]++) touched.push_back(i);
    }
  }
  for (Id j = 0; j < sample; ++j) {
    Id i = audit[j];
    if (i >= rows.size()) return -1;
    Id direct = 0;
    for (Id k : rows[i]) direct += present[k];
    if (direct != counts[i]) return -1;
  }
  Id n = 0;
  for (Id i : touched) {
    Wide hits = counts[i], a = rows[i].size(), b = size;
    Id flags = (100 * hits >= threshold * (a + b - hits)) |
               (2 * (10 * hits >= 9 * std::min(a, b)));
    if (flags) {
      out[2*n] = i;
      out[2*n+1] = flags;
      ++n;
    }
    counts[i] = 0;
  }
  for (Id j = 0; j < known; ++j) present[keys[j]] = false;
  return n;
}
