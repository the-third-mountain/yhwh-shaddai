#ifndef SHDI_FILES_H
#define SHDI_FILES_H

#include <stdbool.h>
#include <stddef.h>

typedef struct {
    char **items;
    size_t count, capacity;
} Strings;

typedef struct {
    char *name, *path;
    unsigned depth;
    bool directory, expanded, selected;
} Entry;

typedef struct {
    char *cwd, *anchor, *root;
    Strings expanded, back, forward;
    Entry *entries;
    size_t count, capacity, selection, scroll;
    bool hidden, icons;
    char filter[256];
} Browser;

typedef struct {
    unsigned long tab;
    char *before, *after;
} LocationChange;

typedef struct {
    LocationChange *entries;
    size_t count, capacity, cursor;
} LocationHistory;

char *path_join(const char *, const char *);
char *path_parent(const char *);
const char *path_leaf(const char *);
const char *path_label(const char *, char *, size_t);
bool strings_add(Strings *, const char *);
void strings_clear(Strings *);
bool browser_start(Browser *, const char *);
void browser_close(Browser *);
bool browser_read(Browser *);
bool browser_go(Browser *, const char *);
bool browser_travel(Browser *, bool forward);
void browser_remap_history(Browser *, const char *source, const char *destination);
bool browser_expand(Browser *, size_t, bool);
Entry *browser_entry(Browser *, size_t);
bool rename_without_replacing(const char *, const char *);
void location_history_record(LocationHistory *, unsigned long, char *before, const char *after);
void location_history_remove_tab(LocationHistory *, unsigned long);
void location_history_clear(LocationHistory *);

#endif
