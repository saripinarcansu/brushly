import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/storage/local_store.dart';

/// Kullanıcının ders tercihleri. Yeni derslerin planı bunlarla hazırlanacak (sunucu gelince, Phase 3+).
/// Cihazda saklanır (uygulama kapanınca da kalır).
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
  ProfileSettings build() {
    final j = ref.watch(localStoreProvider).getJson(StoreKeys.profile);
    if (j is! Map) return const ProfileSettings();
    final level = j['level'], technique = j['technique'];
    return ProfileSettings(
      level: levelSteps.containsKey(level) ? level as String : 'intermediate',
      technique: readyTechniques.contains(technique) ? technique as String : 'pencil',
    );
  }

  void _save() => ref.read(localStoreProvider).setJson(StoreKeys.profile, {'level': state.level, 'technique': state.technique});

  void setLevel(String v) {
    if (!levelSteps.containsKey(v)) return;
    state = state.copyWith(level: v);
    _save();
  }

  void setTechnique(String v) {
    if (!readyTechniques.contains(v)) return;
    state = state.copyWith(technique: v);
    _save();
  }
}

final profileProvider = NotifierProvider<ProfileNotifier, ProfileSettings>(ProfileNotifier.new);
