import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Kullanıcının ders tercihleri. Yeni derslerin planı bunlarla hazırlanacak (sunucu gelince, Phase 3+).
/// ŞİMDİLİK yalnız uygulama açıkken hatırlanır.
class ProfileSettings {
  const ProfileSettings({this.level = 'intermediate', this.technique = 'pencil'});

  final String level; // beginner | intermediate | advanced | professional
  final String technique; // pencil | charcoal | ink | watercolor | colored_pencil

  ProfileSettings copyWith({String? level, String? technique}) =>
      ProfileSettings(level: level ?? this.level, technique: technique ?? this.technique);
}

/// Seviye -> adım aralığı (backend schemas/plan.py LEVEL_STEPS ile aynı).
const levelSteps = {'beginner': '10–14', 'intermediate': '7–9', 'advanced': '4–6', 'professional': '3–4'};

/// Şu an ders planı hazırlanabilen teknikler (backend TECHNIQUES). Yağlı boya ve akrilik: Malzeme rehberiyle (STATE 1.1).
const readyTechniques = ['pencil', 'charcoal', 'ink', 'watercolor', 'colored_pencil'];
const comingTechniques = ['oil', 'acrylic'];

class ProfileNotifier extends Notifier<ProfileSettings> {
  @override
  ProfileSettings build() => const ProfileSettings();

  void setLevel(String v) => state = state.copyWith(level: v);

  void setTechnique(String v) {
    if (readyTechniques.contains(v)) state = state.copyWith(technique: v);
  }
}

final profileProvider = NotifierProvider<ProfileNotifier, ProfileSettings>(ProfileNotifier.new);
