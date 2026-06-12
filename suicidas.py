import sqlite3
import pandas as pd
import numpy as np

print("a ler os dados do csv...")
df = pd.read_csv('suicidios_2010_a_2019.csv', low_memory=False)

df['DTOBITO'] = pd.to_datetime(df['DTOBITO'], errors='coerce')
df['DTNASC'] = pd.to_datetime(df['DTNASC'], errors='coerce')
df['idade'] = np.floor((df['DTOBITO'] - df['DTNASC']).dt.days / 365.25)

print("a ligar a base de dados...")
conn = sqlite3.connect('base_suicidios.db')
cursor = conn.cursor()

print("a criar tabelas...")
cursor.executescript('''
drop view if exists detalhes_obitos;
drop view if exists total_por_estado;
drop view if exists top_10_estados;
drop view if exists casos_por_escolaridade;
drop view if exists casos_por_estado_civil;
drop view if exists media_idade_estado;

drop table if exists suicidios;
drop table if exists estados;
drop table if exists estadocivil;
drop table if exists escolaridade;
drop table if exists causas;

create table estados (
    id_estado integer primary key,
    sigla_estado text
);

create table estadocivil (
    id_estcivil integer primary key,
    estciv text
);

create table escolaridade (
    id_escolaridade integer primary key,
    esc text
);

create table causas (
    id_causa integer primary key,
    causabas text,
    causabas_o text
);

create table suicidios (
    id integer primary key autoincrement,
    ano integer,
    idade integer,
    sexo text,
    estado_id integer,
    estcivil_id integer,
    escolaridade_id integer,
    causa_id integer,
    foreign key (estado_id) references estados(id_estado),
    foreign key (estcivil_id) references estadocivil(id_estcivil),
    foreign key (escolaridade_id) references escolaridade(id_escolaridade),
    foreign key (causa_id) references causas(id_causa)
);
''')

print("a popular tabelas de dimensao...")

estados_unicos = df['estado'].dropna().unique()
df_estados = pd.DataFrame({'estado': estados_unicos})
df_estados['id_estado'] = range(1, len(df_estados) + 1)

df_estados.rename(columns={'estado': 'sigla_estado'}).to_sql(
    'estados', conn, if_exists='append', index=False
)

df['ESTCIV'] = df['ESTCIV'].fillna('nao informado')
df_estciv = pd.DataFrame({'estciv': df['ESTCIV'].unique()})
df_estciv['id_estcivil'] = range(1, len(df_estciv) + 1)
df_estciv.to_sql('estadocivil', conn, if_exists='append', index=False)

df['ESC'] = df['ESC'].fillna('nao informada')
df_esc = pd.DataFrame({'esc': df['ESC'].unique()})
df_esc['id_escolaridade'] = range(1, len(df_esc) + 1)
df_esc.to_sql('escolaridade', conn, if_exists='append', index=False)

df_causas = df[['CAUSABAS', 'CAUSABAS_O']].fillna('nao informado').drop_duplicates()
df_causas['id_causa'] = range(1, len(df_causas) + 1)
df_causas.rename(columns={
    'CAUSABAS': 'causabas',
    'CAUSABAS_O': 'causabas_o'
}, inplace=True)
df_causas.to_sql('causas', conn, if_exists='append', index=False)

print("a processar tabela suicidios...")

df_fato = df.merge(df_estados, on='estado', how='left')
df_fato = df_fato.merge(df_estciv, left_on='ESTCIV', right_on='estciv', how='left')
df_fato = df_fato.merge(df_esc, left_on='ESC', right_on='esc', how='left')
df_fato = df_fato.merge(df_causas, left_on=['CAUSABAS', 'CAUSABAS_O'], right_on=['causabas', 'causabas_o'], how='left')

df_inserir = df_fato[['ano', 'idade', 'SEXO', 'id_estado', 'id_estcivil', 'id_escolaridade', 'id_causa']].copy()

df_inserir.rename(columns={
    'SEXO': 'sexo',
    'id_estado': 'estado_id',
    'id_estcivil': 'estcivil_id',
    'id_escolaridade': 'escolaridade_id',
    'id_causa': 'causa_id'
}, inplace=True)

df_inserir.to_sql('suicidios', conn, if_exists='append', index=False)

print("a criar views...")

cursor.executescript('''
create view detalhes_obitos as
select s.idade, s.sexo, e.sigla_estado
from suicidios s
join estados e on s.estado_id = e.id_estado;

create view total_por_estado as
select e.sigla_estado, count(s.id) as total_casos
from suicidios s
join estados e on s.estado_id = e.id_estado
group by e.sigla_estado;

create view top_10_estados as
select e.sigla_estado, count(s.id) as total_casos
from suicidios s
join estados e on s.estado_id = e.id_estado
group by e.sigla_estado
order by total_casos desc
limit 10;

create view casos_por_escolaridade as
select esc.esc, count(s.id) as total_casos
from suicidios s
join escolaridade esc on s.escolaridade_id = esc.id_escolaridade
group by esc.esc;

create view casos_por_estado_civil as
select ec.estciv, count(s.id) as total_casos
from suicidios s
join estadocivil ec on s.estcivil_id = ec.id_estcivil
group by ec.estciv;

create view media_idade_estado as
select e.sigla_estado, round(avg(s.idade),2) as media_idade
from suicidios s
join estados e on s.estado_id = e.id_estado
group by e.sigla_estado;
''')

conn.commit()

cursor.execute('select * from top_10_estados')
resultados = cursor.fetchall()

for linha in resultados:
    print(linha)


print("processo concluido!")
conn.commit()
 
print("base criada com sucesso!")
 
print("\n===== ESTATÍSTICAS =====")
 
cursor.execute("SELECT COUNT(*) FROM suicidios")
print("Total de registros:", cursor.fetchone()[0])
 
cursor.execute("SELECT COUNT(*) FROM estados")
print("Total de estados:", cursor.fetchone()[0])
 
cursor.execute("SELECT COUNT(*) FROM estadocivil")
print("Total de estados civis:", cursor.fetchone()[0])
 
cursor.execute("SELECT COUNT(*) FROM escolaridade")
print("Total de escolaridades:", cursor.fetchone()[0])
 
cursor.execute("SELECT COUNT(*) FROM causas")
print("Total de causas:", cursor.fetchone()[0])
 
print("\n===== TOP 10 ESTADOS COM MAIS CASOS =====")
 
cursor.execute("""
SELECT *
FROM top_10_estados
""")
 
for row in cursor.fetchall():
    print(row)
 
conn.close()