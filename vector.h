#ifndef GT41_VECTOR_H
#define GT41_VECTOR_H
#include <stdint.h>

/* 40 deterministic input hops and one hop to drain the overlap buffer.
 * Initialize with gt41_start(). Call gt41_next once per block, in order. */
typedef struct {
    uint32_t seed;
    unsigned index;
} gt41_input;

static inline gt41_input gt41_start(void) {
    gt41_input v = {0x1729u, 0};
    return v;
}

static inline int gt41_next(gt41_input *v, float pcm[256]) {
    if (v->index >= 41) return 0;
    for (unsigned i = 0; i < 256; ++i) {
        v->seed = v->seed * 1664525u + 1013904223u;
        int p = (int)((i+256*v->index) % 79u);
        int tri = p < 40 ? p-20 : 59-p;
        int noise = (int)(v->seed>>24)-128;
        pcm[i] = v->index == 40 ? 0.0f : (float)(tri*16+noise) / 1024.0f;
    }
    ++v->index;
    return 1;
}

/* A per-word check for bit-identical builds. For other compilers compare
 * numeric errors with compare.py before drawing a conclusion. */
static inline uint32_t gt41_update(uint32_t tag, const float pcm[256]) {
    for (unsigned i = 0; i < 256; ++i) {
        union { float sample; uint32_t word; } bits;
        bits.sample = pcm[i];
        tag = (tag ^ bits.word) * 16777619u;
    }
    return tag;
}
#endif
