#!/bin/sh
# Adds CMD PartitionScout from this folder to the user's application menu, or
# removes it again with --remove (Spec 039, contracts/archive.md). Writes only
# below ${XDG_DATA_HOME:-$HOME/.local/share}; needs no administrator rights.
# Messages are German if the system language is German, English otherwise.
set -eu

APP=cmd-partitionscout

lang=${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}
case $lang in
    de*) german=1 ;;
    *) german=0 ;;
esac

# say GERMAN ENGLISH: print the message in the user's language.
say() {
    if [ "$german" = 1 ]; then printf '%s\n' "$1"; else printf '%s\n' "$2"; fi
}

fail() {
    say "Fehler: $1" "Error: $2" >&2
    exit 1
}

usage() {
    say "Aufruf: $0 [--remove | --help]" "Usage: $0 [--remove | --help]"
    say "  ohne Option  CMD PartitionScout aus diesem Ordner ins Startmenü eintragen" \
        "  no option    add CMD PartitionScout from this folder to the application menu"
    say "  --remove     den Eintrag wieder entfernen" \
        "  --remove     remove the entry again"
}

mode=install
if [ $# -gt 1 ]; then
    usage >&2
    exit 2
fi
if [ $# -eq 1 ]; then
    case $1 in
        --remove) mode=remove ;;
        --help | -h) usage; exit 0 ;;
        *) say "Unbekannte Option: $1" "Unknown option: $1" >&2; usage >&2; exit 2 ;;
    esac
fi

here=$(cd "$(dirname "$0")" && pwd -P) || fail "Ordner des Skripts nicht gefunden." "folder of the script not found."
case $here in
    *"
"*) fail "Der Pfad des Ordners enthält einen Zeilenumbruch." "the folder's path contains a line break." ;;
esac
program=$here/$APP
template=$here/share/applications/$APP.desktop
data=${XDG_DATA_HOME:-${HOME:?}/.local/share}
entry=$data/applications/$APP.desktop

# Icons of this archive, relative to share/icons/hicolor (e.g. 48x48/apps/cmd-partitionscout.png).
icons() {
    for icon in "$here"/share/icons/hicolor/*/apps/"$APP".png "$here"/share/icons/hicolor/*/apps/"$APP".svg; do
        [ -f "$icon" ] && printf '%s\n' "${icon#"$here"/share/icons/hicolor/}"
    done
    return 0
}

refresh_caches() {
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$data/applications" >/dev/null 2>&1 || true
    fi
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -q -t "$data/icons/hicolor" >/dev/null 2>&1 || true
    fi
}

if [ "$mode" = remove ]; then
    rm -f "$entry" || fail "$entry ließ sich nicht löschen." "could not delete $entry."
    icons | while IFS= read -r icon; do
        rm -f "$data/icons/hicolor/$icon" || exit 1
    done || fail "Symbole ließen sich nicht löschen." "could not delete the icons."
    refresh_caches
    say "Eintrag „CMD PartitionScout“ aus dem Startmenü entfernt." "Removed \"CMD PartitionScout\" from the application menu."
    exit 0
fi

[ -x "$program" ] || fail "$program fehlt oder ist nicht ausführbar." "$program is missing or not executable."
[ -f "$template" ] || fail "$template fehlt." "$template is missing."

# Desktop Entry Specification: inside a quoted Exec argument \ " ` $ need a
# backslash, and every backslash of the value is written twice; % becomes %%.
exec_path=$(printf '%s' "$program" | sed -e 's/\\/\\\\\\\\/g' -e 's/"/\\\\"/g' -e 's/`/\\\\`/g' \
    -e 's/\$/\\\\$/g' -e 's/%/%%/g')
try_path=$(printf '%s' "$program" | sed -e 's/\\/\\\\/g')

mkdir -p "$data/applications" || fail "$data/applications ließ sich nicht anlegen." "could not create $data/applications."
partial=$entry.partial
while IFS= read -r line || [ -n "$line" ]; do
    case $line in
        Exec=*) printf 'Exec="%s"\nTryExec=%s\n' "$exec_path" "$try_path" ;;
        TryExec=*) ;;
        *) printf '%s\n' "$line" ;;
    esac
done <"$template" >"$partial" || fail "$entry ließ sich nicht schreiben." "could not write $entry."
mv -f "$partial" "$entry" || fail "$entry ließ sich nicht schreiben." "could not write $entry."

icons | while IFS= read -r icon; do
    mkdir -p "$(dirname "$data/icons/hicolor/$icon")" && cp -f "$here/share/icons/hicolor/$icon" "$data/icons/hicolor/$icon" \
        || exit 1
done || fail "Symbole ließen sich nicht kopieren." "could not copy the icons."

refresh_caches
say "„CMD PartitionScout“ steht jetzt im Startmenü ($entry)." "\"CMD PartitionScout\" is now in the application menu ($entry)."
say "Entfernen: \"$here/install-menu-entry.sh\" --remove" "To remove it: \"$here/install-menu-entry.sh\" --remove"
