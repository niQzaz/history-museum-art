# Classroom preview (40 visitors)

The feature branch does not change the production GitHub Pages URL or endpoint. Old clients reject snapshots containing more than five players, so test both new client and new server together using the Tuna HTTPS preview before switching Pages.

Windows PowerShell, from a NEW terminal:
```powershell
cd $HOME
git clone -b feat/classroom-capacity --single-branch https://github.com/niQzaz/history-museum-art.git history-museum-classroom
cd history-museum-classroom
npm.cmd ci
npm.cmd test
npm.cmd run build
cd server
go mod download
go test -race ./... # requires CGO and a compatible C compiler; use go test ./... if unavailable
go build -o ../MuseumServer.exe .
cd ..
$env:BIND_HOST = "127.0.0.1"
$env:PORT = "8080"
$env:MUSEUM_CAPACITY = "40"
$env:ALLOWED_ORIGINS = "https://spicy-orca-8866.a.tuna.free"
.\MuseumServer.exe
```

Stop the old MuseumServer.exe with Ctrl+C before launching the new server on port 8080. Keep the Tuna agent running. If the permanent HTTPS domain differs, set ALLOWED_ORIGINS to the actual origin without trailing slash. Do not open router ports or disable Windows Firewall. The server binds only to loopback with the settings above.

Check http://127.0.0.1:8080/health (capacity 40) and the actual Tuna HTTPS address /health. Test the museum at the Tuna address using separate devices; the preview uses same-origin WSS automatically. Test two real visitors and mobile rendering before publishing Pages. The tunnel's bandwidth and connection limits still apply; test with the full classroom when possible.

The Go server supports MUSEUM_CAPACITY=1..40. Colors are reused evenly. Pose transmission and snapshots run at up to 5 Hz; unchanged poses are suppressed except for heartbeats. Each snapshot includes all active players, and each client interpolates between snapshots. The model has 2400 triangles at full detail and 864 at lower detail. Distant models use the lower level of detail; players beyond 40 units are not rendered. The map still includes all received players. Full-room traffic remains quadratic in player count; real network throughput and device FPS need measurements.

After successful testing, update public/data/multiplayer.json to the permanent home WSS address, review and merge the branch, and verify GitHub Pages. Do not publish this endpoint before the home server is ready. Railway can remain available for rollback.
