// Extrai a classe do ESA WorldCover 2020 (v100) nos 2.000 pontos do Artigo 2 (estrato do desenho amostral).
// 1) Suba o arquivo pontos_brasil_2000.csv como asset (Assets > NEW > CSV file), com X = longitude e Y = latitude (na planilha original, as colunas lat e lon estão trocadas; este CSV já está corrigido).
// 2) Troque o caminho abaixo pelo do seu asset e rode. A tabela vai para o Google Drive (pasta GEE_tese).

var pontos = ee.FeatureCollection('users/SEU_USUARIO/pontos_brasil_2000');   // <-- ajustar

var worldcover = ee.ImageCollection('ESA/WorldCover/v100').first().rename('worldcover');

var amostra = worldcover.sampleRegions({
  collection: pontos,
  properties: ['fid', 'longitude', 'latitude'],
  scale: 10,
  geometries: false
});

print('Pontos amostrados:', amostra.size());
print('Distribuição das classes:', amostra.aggregate_histogram('worldcover'));

Export.table.toDrive({
  collection: amostra,
  description: 'worldcover_pontos_brasil_2000',
  folder: 'GEE_tese',
  fileFormat: 'CSV',
  selectors: ['fid', 'longitude', 'latitude', 'worldcover']
});
