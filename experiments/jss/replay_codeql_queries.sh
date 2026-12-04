#!/usr/bin/env bash
set -euo pipefail

experiment_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
oracle_dir="$experiment_dir/external_oracle"
codeql_bin=${PARF_CODEQL_BIN:-/workspace/parf_rebuttal_20260924/tools/codeql/codeql}

run_query() {
    local query_file=$1
    local database_dir=$2
    local result_name=$3
    "$codeql_bin" query run "$query_file" \
        --database="$database_dir" --threads=4 --ram=6144 \
        --output="$oracle_dir/$result_name.bqrs" \
        > "$oracle_dir/$result_name.log" 2>&1
    "$codeql_bin" bqrs decode "$oracle_dir/$result_name.bqrs" \
        --format=json --output="$oracle_dir/$result_name.json"
}

for query_name in calls imports methods overrides classes; do
    run_query "$oracle_dir/spring_queries/$query_name.ql" \
        "$oracle_dir/spring_database_copy" "spring_$query_name"
done
run_query "$oracle_dir/checkstyle_queries/receiver_calls.ql" \
    "$oracle_dir/checkstyle_base_database" checkstyle_calls
run_query "$oracle_dir/checkstyle_queries/class_calls.ql" \
    "$oracle_dir/checkstyle_base_database" checkstyle_class_calls
run_query "$oracle_dir/checkstyle_queries/package_calls.ql" \
    "$oracle_dir/checkstyle_base_database" checkstyle_package_calls
run_query "$oracle_dir/checkstyle_queries/policy_exemptions.ql" \
    "$oracle_dir/checkstyle_mutated_database" checkstyle_policy
python3 "$experiment_dir/score_external_oracle.py"
