set -e

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$script_dir"

if [ -f .env ]; then
	set -a
	. ./.env
	set +a
fi

exec "$script_dir/venv/bin/python" -m uvicorn app.server:app \
	--host 0.0.0.0 \
	--port 8000 \
	--reload-dir "$script_dir/app" \
	--reload