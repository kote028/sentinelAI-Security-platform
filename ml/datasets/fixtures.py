"""Original paired micro-functions for checking defensive input contracts.

Each pair belongs to a distinct task family. C snippets are reviewed as
isolated functions under the stated contract. No targets or runtime inputs.
"""

import json

# (family, intended input contract, declaration, unchecked body, guarded body)
CASES = [
    ("sampling", "p may be null", "int sample(int *p)", "return *p;", "return p ? *p : 0;"),
    (
        "slots",
        "i may exceed n",
        "int slot(int *p, unsigned i, unsigned n)",
        "return p[i];",
        "if (i >= n) return 0; return p[i];",
    ),
    (
        "copy",
        "s is terminated, d has cap bytes",
        "void copy(char *d, unsigned cap, const char *s)",
        "strcpy(d,s);",
        'if (cap) snprintf(d,cap,"%s",s);',
    ),
    (
        "counter",
        "n can reach UINT_MAX; wrapping is forbidden",
        "unsigned increment(unsigned n)",
        "return n+1;",
        "return n == UINT_MAX ? n : n+1;",
    ),
    (
        "ratio",
        "count may be zero",
        "int mean(unsigned total, unsigned count)",
        "return total / count;",
        "if (!count) return 0; return total / count;",
    ),
    (
        "logging",
        "s is externally supplied text",
        "void log_text(const char *s)",
        "printf(s);",
        'printf("%s",s);',
    ),
    (
        "bitmap",
        "bit may exceed the width of unsigned",
        "unsigned mask(unsigned bit)",
        "return 1u << bit;",
        "return bit < sizeof(unsigned)*CHAR_BIT ? 1u << bit : 0;",
    ),
    (
        "packet",
        "buf contains len bytes, which may be zero",
        "int tail(const unsigned char *buf, size_t len)",
        "return buf[len-1];",
        "return len ? buf[len-1] : -1;",
    ),
    (
        "reserve",
        "size may overflow when converted to bytes",
        "void *reserve(size_t size)",
        "return malloc(size * sizeof(long));",
        "if (size > SIZE_MAX / sizeof(long)) return NULL; return malloc(size * sizeof(long));",
    ),
    (
        "record",
        "capacity of dst equals cap, src has n bytes",
        "void record(char *dst, size_t cap, const char *src, size_t n)",
        "memcpy(dst,src,n);",
        "if (n <= cap) memcpy(dst,src,n);",
    ),
    (
        "port",
        "port must fit a uint16_t",
        "int set_port(unsigned port)",
        "return (uint16_t)port;",
        "if (port > UINT16_MAX) return -1; return (uint16_t)port;",
    ),
    (
        "file",
        "opening the path may fail",
        "int first(const char *path)",
        'FILE *f=fopen(path,"rb"); int c=fgetc(f); fclose(f); return c;',
        'FILE *f=fopen(path,"rb"); if (!f) return EOF; int c=fgetc(f); fclose(f); return c;',
    ),
    (
        "format",
        "msg may be longer than 15 bytes",
        "void label(const char *msg)",
        'char s[16]; sprintf(s,"%s",msg); emit(s);',
        'char s[16]; snprintf(s,sizeof(s),"%s",msg); emit(s);',
    ),
    (
        "allocation",
        "allocation can fail",
        "int *create(void)",
        "int *p=malloc(sizeof(*p)); *p=1; return p;",
        "int *p=malloc(sizeof(*p)); if (p) *p=1; return p;",
    ),
    (
        "block",
        "reads may return a short count",
        "int block(FILE *f)",
        "unsigned x; fread(&x,sizeof(x),1,f); return x;",
        "unsigned x; if (fread(&x,sizeof(x),1,f) != 1) return -1; return x;",
    ),
    (
        "alignment",
        "alignment a can be zero",
        "unsigned rem(unsigned n, unsigned a)",
        "return n%a;",
        "return a ? n%a : 0;",
    ),
    (
        "budget",
        "cost can exceed balance, underflow forbidden",
        "unsigned debit(unsigned balance, unsigned cost)",
        "return balance-cost;",
        "if (cost > balance) return 0; return balance-cost;",
    ),
    (
        "stream",
        "argument may be a negative signed char",
        "int alpha(char x)",
        "return isalpha(x);",
        "return isalpha((unsigned char)x);",
    ),
    (
        "attribute",
        "lookup may return NULL",
        "size_t name_size(int id)",
        "return strlen(lookup(id));",
        "const char *s=lookup(id); return s ? strlen(s) : 0;",
    ),
    (
        "parse",
        "strtol may encounter invalid characters",
        "int number(const char *s)",
        "return (int)strtol(s,NULL,10);",
        "char *end; errno=0; long x=strtol(s,&end,10); if (errno || end==s || *end || x>INT_MAX || x<INT_MIN) return -1; return (int)x;",
    ),
    (
        "move",
        "source and destination ranges can overlap",
        "void slide(char *dst,const char *src,size_t n)",
        "memcpy(dst,src,n);",
        "memmove(dst,src,n);",
    ),
    (
        "serial",
        "embedded NUL must terminate the received label within n bytes",
        "size_t width(const char *p,size_t n)",
        "return strlen(p);",
        "return strnlen(p,n);",
    ),
    (
        "multiply",
        "doubled size must fit in size_t",
        "size_t twice(size_t n)",
        "return n << 1;",
        "if (n > SIZE_MAX/2) return 0; return n << 1;",
    ),
    (
        "cursor",
        "pos may be past end (indices into the same array)",
        "size_t available(size_t pos,size_t end)",
        "return end-pos;",
        "return pos <= end ? end-pos : 0;",
    ),
]


def rows():
    for group, contract, declaration, unchecked, guarded in CASES:
        for label, body in [(1, unchecked), (0, guarded)]:
            yield dict(
                project=group, contract=contract, label=label, code=f"{declaration} {{ {body} }}"
            )


if __name__ == "__main__":
    for row in rows():
        print(json.dumps(row))
