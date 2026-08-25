set -e

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$script_dir"

if [ -f .env ]; then
	set -a
	. ./.env
	set +a
fi

exec "$script_dir/venv/bin/rq" worker --with-scheduler --url redis://valkey:6379