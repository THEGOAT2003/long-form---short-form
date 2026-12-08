# Project specification

Build a locally operated content analysis and editing tool that identifies engaging moments in long-form video and turns them into short clips. Podcasts and interviews are the first supported niche.

## Podcast MVP

- Import local recordings and support multi-hour episodes with multiple speakers.
- Extract audio and produce accurate timestamped transcripts. Automatic speaker identification and tracking are optional after the MVP.
- Use a local language model to propose and rank clips by content quality. Allow users to configure clip count and duration.
- Validate selected ranges against the source and extract the video and audio.
- Produce vertical 9:16 clips with synchronized subtitles. Support preview, export, and basic feedback.
- Manage temporary files and storage with configurable locations and retention. Keep source videos intact.

The MVP runs without paid AI APIs or dependencies on Twitch or YouTube APIs. Favor free and open-source tooling.

The initial quality target is a two-hour podcast yielding five clips, of which a human reviewer judges at least three worth publishing. This is a validation target.

## Future scope

Consider gaming, football and other sports, IRL livestreams, and vlogs only after validating the podcast engine. Future intelligence may use curated examples across performance levels, source-to-clip matches, human feedback, and metrics such as retention, completion, shares, and engagement. Validate ranking on representative held-out data before relying on it. Small datasets and raw engagement metrics alone are insufficient evidence of predictive quality. Computer vision, speaker tracking, advanced editing, and livestream chat analysis can be evaluated as later needs.
