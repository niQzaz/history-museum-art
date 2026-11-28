# Multiplayer preview

The main branch and its GitHub Pages deployment are unchanged. The feature branch contains one public shared gallery for up to five simultaneous visitors. No accounts or room codes. The sixth visitor retains the complete single-player experience and retries automatically.

## Railway preview (no computer required)

1. Sign in at https://railway.com/ using GitHub.
2. Create an empty project/service, connect niQzaz/history-museum-art as the GitHub source, select branch feat/multiplayer-museum, root directory /.
3. Deploy the selected branch. Railway builds the root Dockerfile (frontend assets and Go backend). It injects PORT. Do not add a database.
4. Under Settings > Networking > Public Networking generate a domain. If a target port is requested, use the detected port or the value of PORT (default 8080).
5. Open https://YOUR-DOMAIN/health (expected {"ok":true}), then https://YOUR-DOMAIN/. The preview uses the same-origin /ws endpoint automatically.
6. Open the preview in two devices or two independent tabs. Enter the museum in both, move apart, and look at the other visitor. Verify that the visitor count reaches 2/5, movement is smooth, and a departed visitor disappears. Try five clients, then a sixth; close one and confirm the sixth reconnects.

The preview also serves the museum files so this branch can be tested without changing production. Asset delivery on Railway consumes its usage allowance.

## Production on GitHub Pages (only after approval)

Edit public/data/multiplayer.json in the feature branch:
```json
{"url":"wss://YOUR-DOMAIN/ws"}
```
Use the actual Railway public domain. Do not enter any credentials. Once reviewed and tested, merge into main; existing Pages workflow deploys the new client. Railway can continue deploying from the feature branch, or be switched to main after merge. The original Pages address stays the same. If the connection fails, the gallery and catalog still work in single-player mode.

## Development

Run npm ci, npm test, npm run build at repository root. Run go test -race ./... in server/. For a local integrated preview, run from root:
```sh
(cd server && go build -o ../museum-server .)
./museum-server
```
Open http://localhost:8080/. Alternatively docker build -t museum-multiplayer . and docker run --rm -p 8080:8080 museum-multiplayer.

The procedural rabbit mascot has approximately 2400 triangles, shared GPU geometry, colored accessories, and animated arms/legs. The model is an original approximation, not an imported official Rabbids asset. Players have no mutual collision and are shown on the map at opening time. First-person camera remains unchanged.

## Limits

Position messages are sent up to 10 Hz when changing, with an idle heartbeat. Server accepts 5 connections, rate-limits messages, validates finite coordinates and museum bounds, rejects unrelated browser origins, and discards state when the connection ends. This is not a competitive game: server does not simulate collision or authorize movement, and anonymous users could occupy slots. No persistent database, personal profile, chat, or voice. All clients need internet to reach Railway. The separate offline HTML release is unchanged.

CI runs JS tests, Go tests with race detection, and Docker build. Manual cross-device WebGL and Railway deployment checks remain necessary. Railway free credits and sleep behavior are subject to its current limits. Do not merge until the preview works on actual devices.
