#include "vector.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

/* Produce deterministic floating-point input words or check 41 output hops. */
int main(int argc, char **argv) {
    int read_output = argc == 2 && strcmp(argv[1], "check") == 0;
    if (argc != 2 || (!read_output && strcmp(argv[1], "input") != 0)) {
        fputs("Use vector input or vector check < output.hex\n", stderr);
        return 2;
    }
    float pcm[256];
    uint32_t tag = 2166136261u;
    gt41_input v = gt41_start();
    while (gt41_next(&v, pcm)) {
        for (int i = 0; i < 256; ++i) {
            union { float sample; uint32_t word; } bits;
            if (read_output) {
                if (scanf("%8" SCNx32, &bits.word) != 1) return 2;
                pcm[i] = bits.sample;
                if (!(pcm[i] < 2.0f && pcm[i] > -2.0f)) return 2;
            } else {
                bits.sample = pcm[i];
                printf("%08" PRIx32 "\n", bits.word);
            }
        }
        if (read_output) tag = gt41_update(tag, pcm);
    }
    if (!read_output) return ferror(stdout) != 0;
    char extra;
    if (scanf(" %c", &extra) == 1 || ferror(stdin)) return 2;
    printf("GT41 %08" PRIx32 "\n", tag);
    return tag == 0xc3e34e4fu ? 0 : 1;
}
