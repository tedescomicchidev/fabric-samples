#!/usr/bin/env bash
# Create the T&T exception workbench project (tutorial part 8.4) with the documented Rayfin CLI commands:
#   1. scaffold from the data app template   2. add the TrackTraceUX semantic model connector
#   3. install the connector packages the CLI prints   4. copy the T&T kit (tt/) into the project
# Usage: ./setup_workbench.sh <app-name> "<workspace name>" <workspace-id> <semantic-model-id>
set -euo pipefail

if [ $# -ne 4 ]; then
  echo "Usage: $0 <app-name> \"<workspace name>\" <workspace-id> <semantic-model-id>" >&2
  echo "The last cell of notebooks/setup_experiences.ipynb prints the two IDs." >&2
  exit 2
fi
APP="$1"; WS_NAME="$2"; WS_ID="$3"; MODEL_ID="$4"
KIT="$(cd "$(dirname "$0")" && pwd)/tt"
command -v node >/dev/null || { echo "Install Node.js first." >&2; exit 1; }
[ -e "$APP" ] && { echo "The folder $APP already exists. Pick another app name." >&2; exit 1; }

echo "== 1/4 Scaffolding $APP from the data app template"
npm create @microsoft/rayfin@latest -- "$APP" --template dataapp --workspace "$WS_NAME"
cd "$APP"

echo "== 2/4 Adding the semantic model connector 'ttmodel' (TrackTraceUX)"
OUT="$(npx rayfin connector add --type fabric-semanticmodel --workspace-id "$WS_ID" --item-id "$MODEL_ID" \
       --name ttmodel --operations executeQuery 2>&1 | tee /dev/stderr)"

echo "== 3/4 Installing the connector packages"
INSTALL="$(printf '%s\n' "$OUT" | grep -Eo 'npm (install|i) [^`"]*@microsoft/rayfin[^`"]*' | head -1 || true)"
if [ -n "$INSTALL" ]; then
  echo "Running: $INSTALL"
  $INSTALL
else
  echo "The CLI didn't print an install command this script recognizes. Run the npm install command it printed above."
fi

echo "== 4/4 Copying the T&T kit to $APP/tt"
mkdir -p tt
cp -R "$KIT"/. tt/
echo
echo "Done. Next:"
echo "  cd $APP && code .      # give GitHub Copilot the prompt in tt/copilot-prompt.md"
echo "  npm run dev            # try it locally"
echo "  npx rayfin up          # deploy it to the workspace"
