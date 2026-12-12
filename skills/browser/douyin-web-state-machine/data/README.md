# Runtime data

This directory is the skill's default archive root. Each task gets its own
folder:

```text
data/<task-slug>/media/<aweme_id>/video.mp4
data/<task-slug>/metadata/videos.jsonl
data/<task-slug>/raw/<aweme_id>.json.gz
```

Keep this directory out of version control and out of skill updates. It can be
large (videos are stored here).
