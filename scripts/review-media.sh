# shellcheck shell=bash
# Media evidence collection and video frame sampling for scripts/review.sh.
# Sourced by review.sh. Uses dir, media, pr_diff; sets has_media.

collect_review_media() {
  echo "# Evidence media" > "$media/index.md"
  index_folder() { # index_folder <dir> <origin>: lists images and turns videos into sampled frames.
    local d=$1 origin=$2 v i out
    while IFS= read -r v; do
      if ! command -v ffmpeg >/dev/null; then echo "- $v ($origin): video not sampled, ffmpeg missing" >> "$media/index.md"; continue; fi
      out="${v%.*}_frames"
      mkdir -p "$out"
      # shortcut: one frame every 5 s, at most 24; raise for long clips if a review needs more.
      ffmpeg -loglevel error -i "$v" -vf fps=1/5 -frames:v 24 "$out/t%03d.jpg"
      echo "- $v ($origin): sampled frames in $out (frame N is at about (N-1)*5 s)" >> "$media/index.md"
      rm -f "$v"
    done < <(find "$d" -type f \( -iname '*.mp4' -o -iname '*.webm' -o -iname '*.mov' \))
    while IFS= read -r i; do
      echo "- $i ($origin)" >> "$media/index.md"
    done < <(find "$d" -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.gif' -o -iname '*.webp' \) ! -path '*_frames/*')
  }
  local tags tag f
  tags=$(grep -oE 'releases/tag/[A-Za-z0-9._-]+' "$dir/pr.json" | sed 's#releases/tag/##' | sort -u || true)
  for tag in $tags; do
    gh release download "$tag" -D "$media/release/$tag" -p '*.png' -p '*.jpg' -p '*.jpeg' -p '*.mp4' -p '*.webm' --clobber 2>/dev/null || continue
    index_folder "$media/release/$tag" "release $tag"
  done
  { pr_diff --name-only | grep -iE '\.(png|jpe?g|gif|webp|mp4|webm|mov)$' || true; } | while IFS= read -r f; do
    [ -f "$f" ] || continue
    mkdir -p "$media/pr/$(dirname "$f")"
    cp "$f" "$media/pr/$f"
  done
  [ -d "$media/pr" ] && index_folder "$media/pr" "committed in the PR"
  has_media=$(grep -c '^- ' "$media/index.md" || true)
}
