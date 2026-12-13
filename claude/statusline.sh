#!/bin/bash
# Pure-style status line: blue dir, dim model, context bar, usage, then bold cyan git branch as "🌿 (main*)" (* if dirty)
input=$(cat)
sep=$(printf " \033[2;90m|\033[0m ")  # dim gray separator between segments
cwd=$(echo "$input" | jq -r '.workspace.current_dir // .cwd // empty')
model=$(echo "$input" | jq -r '.model.display_name // empty')
used=$(echo "$input" | jq -r '.context_window.used_percentage // empty')

dir="${cwd/#$HOME/~}"
out=$(printf '\033[34m%s\033[0m' "$dir")

if [ -n "$cwd" ]; then
  branch=$(git -C "$cwd" --no-optional-locks symbolic-ref --short HEAD 2>/dev/null \
    || git -C "$cwd" --no-optional-locks rev-parse --short HEAD 2>/dev/null)
  if [ -n "$branch" ]; then
    dirty=""
    if [ -n "$(git -C "$cwd" --no-optional-locks status --porcelain 2>/dev/null | head -n 1)" ]; then
      dirty="*"
    fi
    branch_seg=$(printf '🌿 \033[1;36m(%s%s)\033[0m' "$branch" "$dirty")
  fi
fi

[ -n "$model" ] && out="$out$sep$(printf '\033[2m%s\033[0m' "$model")"

# Helpers: all numeric fields are optional; missing/null/non-numeric yields empty.
num() { echo "$input" | jq -r "(${1}) | select(type==\"number\") // empty" 2>/dev/null; }
tok() { awk -v n="$1" 'BEGIN{ if (n>=1000000) printf "%.1fM", n/1000000; else if (n>=1000) printf "%.0fk", n/1000; else printf "%d", n }'; }
# Usage segments, joined by $sep as "⚡ █████░░░░░ 47% (94k/200k) | 5h: 20% | 7d: 58%"; each is skipped when its data is missing.
segs=()
ctx_used=$(num '.context_window.total_input_tokens')
ctx_size=$(num '.context_window.context_window_size')
if [ -n "$used" ]; then
  # Context bar: emoji by threshold, 10 cells; each filled cell takes its colour from its
  # position on a green -> yellow -> red truecolor gradient, empty cells are dim shading.
  s=$(awk -v u="$used" 'BEGIN{
    e = u >= 90 ? "🚨" : u >= 70 ? "🔥" : u >= 20 ? "⚡" : "🟢"
    w = 10; f = int(u * w / 100 + 0.5); if (f > w) f = w
    bar = ""
    for (i = 0; i < w; i++) {
      if (i < f) {
        p = (w > 1) ? i / (w - 1) : 0
        if (p < 0.5) { r = int(510 * p); g = 200 } else { r = 255; g = int(400 * (1 - p)) }
        bar = bar sprintf("\033[38;2;%d;%d;60m█", r, g)
      } else bar = bar "\033[2m░"
      bar = bar "\033[0m"
    }
    printf "%s %s %.0f%%", e, bar, u
  }')
  [ -n "$ctx_used" ] && [ -n "$ctx_size" ] && s="$s ($(tok "$ctx_used")/$(tok "$ctx_size"))"
  segs+=("$s")
fi
pct=$(num '.rate_limits.five_hour.used_percentage')
[ -n "$pct" ] && segs+=("$(printf '5h: %.0f%%' "$pct")")
pct=$(num '.rate_limits.seven_day.used_percentage')
[ -n "$pct" ] && segs+=("$(printf '7d: %.0f%%' "$pct")")

if [ ${#segs[@]} -gt 0 ]; then
  usage="${segs[0]}"
  for s in "${segs[@]:1}"; do usage="$usage$sep$s"; done
  out="$out$sep$usage"
fi

# Git branch goes last.
[ -n "$branch_seg" ] && out="$out$sep$branch_seg"

printf '%s' "$out"
