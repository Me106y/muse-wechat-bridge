# Notice

`muse-wechat-bridge` is a derivative work based on
[gfydfhcf/wechat-ilink-muse-bridge](https://github.com/gfydfhcf/wechat-ilink-muse-bridge),
used under the MIT License. The original copyright notice and license text are
preserved in [`LICENSE`](LICENSE).

This repository is maintained by Me106y and is not the official upstream
project. Modifications by Me106y include Muse side-chat routing from WeChat
(create / switch / current / return-to-entry commands, correlation-verified
reply return, idempotency and timeout handling), an opt-in scheduled
proactive-send pattern (bound primary account only, idempotency keys,
sent-marker), generalized configuration, documentation, and tests.

Upstream changes can be followed via the `upstream` git remote pointing to
https://github.com/gfydfhcf/wechat-ilink-muse-bridge.git.
