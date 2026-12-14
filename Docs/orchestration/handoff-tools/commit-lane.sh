# usage: bash cm.sh <worktree-name> <message> [exclude-regex]
L=C:/Users/Dell/lanes; W=$L/$1; ex=${3:-^$}
T=/mnt/c/Users/Dell/AppData/Local/Temp/mfp-$1.txt; TW=C:/Users/Dell/AppData/Local/Temp/mfp-$1.txt
git.exe -C $W status --porcelain --untracked-files=all < /dev/null | tr -d '\r' | sed 's/^...//' | grep -vE "$ex|Docs/orchestration/wave-fe-check.sh|mf-mockups/|-packet\.md$" > $T
[ -s $T ] || { echo "$1: nothing"; exit 0; }
git.exe -C $W add --pathspec-from-file=$TW < /dev/null 2>/dev/null
git.exe -C $W commit -q -m "$2

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>" < /dev/null
echo "$1: $(git.exe -C $W log --oneline -1 < /dev/null | cut -c1-70) [$(git.exe -C $W show --name-only --format= HEAD < /dev/null | grep -c .) files, left $(git.exe -C $W status --porcelain < /dev/null | grep -vE 'wave-fe-check|mf-mockups|packet' | wc -l)]"
rm -f $T
