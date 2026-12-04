"""Explicit availability policy; a failed source is never called rejected."""
PRIORITY=('typed_heuristic','graphrag','proof_strategy')


def select_verified(rows,threshold):
    if len(rows)!=3 or {r['source'] for r in rows}!=set(PRIORITY):
        raise ValueError('All configured sources must have an explicit record')
    fields={'source','status','train_metrics','rule','library_sha256'}
    if any(set(r)-fields for r in rows): raise ValueError('Selection accepts training-only source records')
    failed=[r['source'] for r in rows if r['status'] not in ('admitted','candidate_rejected')]
    accepted=[r for r in rows if r['status']=='admitted']
    for r in accepted:
        if not r['rule'] or not r['library_sha256'] or r['train_metrics']['f1']<threshold:
            raise ValueError('Accepted source lacks native admission evidence')
    if not accepted:
        return dict(status='incomplete_sources' if failed else 'completed_no_admission',selected_source=None,failed_sources=failed)
    best=min(accepted,key=lambda r:(-r['train_metrics']['f1'],PRIORITY.index(r['source'])))
    return dict(status='selected_with_failed_sources' if failed else 'selected',selected_source=best['source'],
        train_f1=best['train_metrics']['f1'],rule=best['rule'],library_sha256=best['library_sha256'],failed_sources=failed,
        selection_rule='Only natively admitted sources; highest training F1; fixed priority; failed sources disclosed')
