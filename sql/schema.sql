-- SIA — esquema reconstruído a partir do código. Valide e ajuste antes de usar em produção.

create table if not exists public.erros (
  id         bigint generated always as identity primary key,
  codigo     text not null unique,           -- ex.: E05 (sempre maiúsculo)
  nome       text not null,
  causa      text,
  severidade text check (severidade in ('critico','aviso','info'))
);

create table if not exists public.parametros (
  id              bigint generated always as identity primary key,
  codigo          text not null unique,      -- ex.: P401
  numero          integer,                   -- usado na ordenação das listas
  nome            text not null,
  categoria       text,
  ajuste_fabrica  text,
  unidade         text,
  somente_leitura boolean default false,
  desabilitado    boolean default false
);

create table if not exists public.manuais_pdf (
  id       bigint generated always as identity primary key,
  content  text not null,                    -- trecho (chunk) de 500 a 1500 caracteres
  metadata jsonb
);

create table if not exists public.cco_localizacoes (
  id         bigint generated always as identity primary key,
  item       integer,                        -- ordenação da lista
  descricao  text not null,                  -- nome da instalação (campo principal de busca)
  sistema    text,                           -- tipo: Reservatório, Poço, EEE...
  localidade text,
  endereco   text,
  latitude   text,
  longitude  text,
  google_maps text
);

create table if not exists public.historico_manutencao (
  id                bigint generated always as identity primary key,
  telegram_user_id  text,
  operador          text,
  tipo_consulta     text,                    -- ERRO, PARAM, LOCAL, PERGUNTA...
  codigo_referencia text,
  pergunta          text,
  resposta          text,
  data_hora         timestamptz not null default now()
);

create table if not exists public.registros_manuais (
  id              bigint generated always as identity primary key,
  operador        text,
  titulo          text,
  local           text,
  equipamento     text,
  data_ocorrencia text,                      -- texto livre, não é timestamp
  descricao       text,
  status          text not null default 'aberto'
                  check (status in ('aberto','em andamento','resolvido','fechado')),
  criado_em       timestamptz not null default now()
);

create index if not exists idx_historico_tipo_data on public.historico_manutencao (tipo_consulta, data_hora desc);
create index if not exists idx_registros_criado on public.registros_manuais (criado_em desc);

-- O bot usa a chave de serviço. Ative RLS para impedir acesso direto com a chave anon.
alter table public.erros enable row level security;
alter table public.parametros enable row level security;
alter table public.manuais_pdf enable row level security;
alter table public.cco_localizacoes enable row level security;
alter table public.historico_manutencao enable row level security;
alter table public.registros_manuais enable row level security;
