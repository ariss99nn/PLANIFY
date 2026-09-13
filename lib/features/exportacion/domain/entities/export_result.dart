/// Resultado de una exportación de datos.
///
/// [filePath] solo aplica en Android/iOS/Desktop (archivo temporal real,
/// abrible con `open_filex`). En Web no existe filesystem accesible: la
/// descarga la dispara el propio navegador, así que [filePath] queda en
/// null -- usar [isWeb] para distinguir ambos casos sin importar código
/// específico de plataforma en la UI.
class ExportResult {
  final String  fileName;
  final int     sizeBytes;
  final String? filePath;

  const ExportResult({
    required this.fileName,
    required this.sizeBytes,
    this.filePath,
  });

  bool get isWeb => filePath == null;
}
