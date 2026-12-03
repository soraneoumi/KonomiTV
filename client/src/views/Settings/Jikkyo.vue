<template>
    <!-- ベース画面の中にそれぞれの設定画面で異なる部分を記述する -->
    <SettingsBase>
        <h2 class="settings__heading">
            <a v-ripple class="settings__back-button" @click="$router.back()">
                <Icon icon="fluent:chevron-left-12-filled" width="27px" />
            </a>
            <Icon icon="bi:chat-left-text-fill" width="19px" />
            <span class="ml-3">ニコニコ実況</span>
        </h2>
        <div class="settings__content">
            <div class="settings__item settings__item--switch">
                <label class="settings__item-heading" for="connect_to_niconico_jikkyo">ニコニコ実況に接続する</label>
                <label class="settings__item-label" for="connect_to_niconico_jikkyo">
                    オンにすると、ライブ視聴中にニコニコ実況のコメントを受信します。<br>
                    オフにすると、ニコニコ実況には一切接続しません。ニコニコ実況で障害が発生しているときなどにオフにしてください。<br>
                </label>
                <v-switch class="settings__item-switch" color="primary" id="connect_to_niconico_jikkyo" hide-details
                    v-model="settingsStore.settings.connect_to_niconico_jikkyo">
                </v-switch>
            </div>
            <div class="settings__item">
                <div class="settings__item-heading">コメントのミュート設定</div>
                <div class="settings__item-label">
                    表示したくないコメントを、映像上やコメントリストに表示しないようにミュートできます。<br>
                </div>
                <div class="settings__item-label mt-2">
                    デフォルトでは、下記のミュート設定がオンになっています。<br>
                    これらのコメントも表示したい方は、適宜オフに設定してください。<br>
                    <ul class="ml-5 mt-2">
                        <li>露骨な表現を含むコメントをミュートする</li>
                        <li>ネガティブな表現、差別的な表現、政治的に偏った表現を含むコメントをミュートする</li>
                        <li>文字サイズが大きいコメントをミュートする</li>
                    </ul>
                </div>
            </div>
            <v-btn class="settings__save-button mt-4" variant="flat" @click="comment_mute_settings_modal = !comment_mute_settings_modal">
                <Icon icon="heroicons-solid:filter" height="19px" />
                <span class="ml-1">コメントのミュート設定を開く</span>
            </v-btn>
            <v-divider class="mt-6"></v-divider>
            <div class="settings__quote mt-7">
                「コメントを表示」「コメントを無制限に表示」「コメントの不透明度」の各設定は、<br>プレイヤー下にある設定アイコン ⚙️ からも随時変更できます。<br>
            </div>
            <div class="settings__item settings__item--switch settings__item--sync-disabled">
                <label class="settings__item-heading" for="show_comment">コメントを表示</label>
                <label class="settings__item-label" for="show_comment">
                    プレイヤーにニコニコ実況のコメントを流すかどうかを設定します。<br>
                    コメントを非表示にしても、画面右側にあるパネルのコメントリストには表示されます。<br>
                </label>
                <v-switch class="settings__item-switch" color="primary" id="show_comment" hide-details
                    v-model="show_comment">
                </v-switch>
            </div>
            <div class="settings__item settings__item--switch settings__item--sync-disabled">
                <label class="settings__item-heading" for="show_comment_unlimited">コメントを無制限に表示</label>
                <label class="settings__item-label" for="show_comment_unlimited">
                    オンにすると、コメントの重なりを許容し、可能な限り多くのコメントを表示します。<br>
                    コメントが多い番組でオンにすると、映像が見づらくなる可能性があります。<br>
                </label>
                <v-switch class="settings__item-switch" color="primary" id="show_comment_unlimited" hide-details
                    v-model="show_comment_unlimited">
                </v-switch>
            </div>
            <div class="settings__item settings__item--sync-disabled">
                <div class="settings__item-heading">コメントの不透明度</div>
                <div class="settings__item-label">
                    プレイヤーに流れるコメントの不透明度を設定します。<br>
                    0% に設定するとコメントが完全に透明になり、100% に設定すると完全に不透明になります。<br>
                </div>
                <v-slider class="settings__item-form" color="primary" show-ticks="always" thumb-label hide-details
                    :step="0.05" :min="0" :max="1" v-model="comment_opacity">
                    <template #thumb-label="{ modelValue }">
                        {{ Math.round(modelValue * 100) }}%
                    </template>
                </v-slider>
            </div>
            <v-divider class="mt-6"></v-divider>
            <div class="settings__item">
                <div class="settings__item-heading">コメントの速さ</div>
                <div class="settings__item-label">
                    プレイヤーに流れるコメントの速さを設定します。<br>
                    たとえば 1.2 に設定すると、コメントが 1.2 倍速く流れます。<br>
                </div>
                <v-slider class="settings__item-form" color="primary" show-ticks="always" thumb-label hide-details
                    :step="0.1" :min="0.5" :max="2" v-model="settingsStore.settings.comment_speed_rate">
                </v-slider>
            </div>
            <div class="settings__item">
                <div class="settings__item-heading">コメントの文字サイズ</div>
                <div class="settings__item-label">
                    プレイヤーに流れるコメントの文字サイズの基準値を設定します。<br>
                    実際の文字サイズは画面サイズに合わせて調整されます。デフォルトの文字サイズは 34px です。<br>
                </div>
                <v-slider class="settings__item-form" color="primary" show-ticks="always" thumb-label hide-details
                    :step="1" :min="20" :max="60" v-model="settingsStore.settings.comment_font_size">
                </v-slider>
            </div>
        </div>
        <CommentMuteSettings :modelValue="comment_mute_settings_modal" @update:modelValue="comment_mute_settings_modal = $event" />
    </SettingsBase>
</template>
<script lang="ts">

import { mapStores } from 'pinia';
import { defineComponent } from 'vue';

import CommentMuteSettings from '@/components/Settings/CommentMuteSettings.vue';
import useSettingsStore from '@/stores/SettingsStore';
import SettingsBase from '@/views/Settings/Base.vue';

export default defineComponent({
    name: 'Settings-Jikkyo',
    components: {
        SettingsBase,
        CommentMuteSettings,
    },
    data() {
        return {

            // コメントのミュート設定のモーダルを表示するか
            comment_mute_settings_modal: false,

            // コメントを表示するか (LocalStorage: dplayer-danmaku-show)
            show_comment: true,

            // コメントを無制限に表示するか (LocalStorage: dplayer-danmaku-unlimited)
            show_comment_unlimited: false,

            // コメントの不透明度 (LocalStorage: dplayer-danmaku-opacity)
            comment_opacity: 0.5,
        };
    },
    watch: {
        show_comment(new_value: boolean) {
            // コメント表示設定を LocalStorage に保存する
            localStorage.setItem('dplayer-danmaku-show', new_value ? '1' : '0');
        },
        show_comment_unlimited(new_value: boolean) {
            // コメント無制限表示設定を LocalStorage に保存する
            localStorage.setItem('dplayer-danmaku-unlimited', new_value ? '1' : '0');
        },
        comment_opacity(new_value: number) {
            // コメント不透明度設定を LocalStorage に保存する
            localStorage.setItem('dplayer-danmaku-opacity', new_value.toString());
        },
    },
    computed: {
        ...mapStores(useSettingsStore),
    },
    created() {

        // LocalStorage からコメント表示設定を読み込む
        const show_comment_raw = localStorage.getItem('dplayer-danmaku-show');
        if (show_comment_raw !== null) {
            this.show_comment = show_comment_raw === '1';
        }

        // LocalStorage からコメント無制限表示設定を読み込む
        const show_comment_unlimited_raw = localStorage.getItem('dplayer-danmaku-unlimited');
        if (show_comment_unlimited_raw !== null) {
            this.show_comment_unlimited = show_comment_unlimited_raw === '1';
        }

        // LocalStorage からコメント透明度設定を読み込む
        const comment_opacity_raw = localStorage.getItem('dplayer-danmaku-opacity');
        if (comment_opacity_raw !== null) {
            this.comment_opacity = parseFloat(comment_opacity_raw);
        }
    },
});

</script>
