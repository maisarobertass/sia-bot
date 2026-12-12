-- Dados FICTÍCIOS apenas para testar o fluxo. Substitua pelo conteúdo do manual do seu equipamento.

insert into public.erros (codigo, nome, causa, severidade) values
  ('E01', 'Erro de exemplo A', 'Causa fictícia A', 'critico'),
  ('E02', 'Erro de exemplo B', 'Causa fictícia B', 'aviso'),
  ('E03', 'Erro de exemplo C', 'Causa fictícia C', 'info');

insert into public.parametros (codigo, numero, nome, categoria, ajuste_fabrica, unidade, somente_leitura, desabilitado) values
  ('P101', 101, 'Parâmetro de exemplo 1', 'Rampa', '10', 's', false, false),
  ('P201', 201, 'Parâmetro de exemplo 2', 'Proteção', '100', '%', false, false);

insert into public.manuais_pdf (content, metadata) values
  ('Trecho fictício de manual: para reiniciar o equipamento, desligue a alimentação, aguarde e religue.', '{"fonte":"manual-exemplo","pagina":1}');

insert into public.cco_localizacoes (item, descricao, sistema, localidade, endereco, latitude, longitude, google_maps) values
  (1, 'Reservatório Exemplo R1', 'Reservatório', 'Cidade Exemplo', 'Rua Exemplo, 100', '-0.000000', '-0.000000', null),
  (2, 'Poço Exemplo P1',         'Poço',         'Cidade Exemplo', null, null, null, null);
