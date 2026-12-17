create table if not exists public.analyses (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null,
    filename text not null,
    ats_score double precision not null default 0,
    keyword_match double precision not null default 0,
    missing_keywords jsonb not null default '[]'::jsonb,
    created_at timestamptz not null default now(),
    analysis_result jsonb not null default '{}'::jsonb
);

alter table public.analyses enable row level security;
