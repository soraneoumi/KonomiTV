
import { throttle } from '@github/mini-throttle';
import DPlayer from 'dplayer';

import Channels from '@/services/Channels';
import PlayerManager from '@/services/player/PlayerManager';
import useChannelsStore from '@/stores/ChannelsStore';
import usePlayerStore from '@/stores/PlayerStore';
import useSettingsStore from '@/stores/SettingsStore';
import Utils, { dayjs, CommentUtils } from '@/utils';


export interface ICommentData {
    id: number;
    text: string;
    time: string;
    user_id: string;
    premium: string | number | null;
}

/** A comment as the server's jikkyo comment stream sends it */
interface IJikkyoLiveComment {
    no: number;
    text: string;
    at: number;
    user_id: string;
    color: string;
    type: 'top' | 'right' | 'bottom';
    size: 'big' | 'medium' | 'small';
}

type JikkyoStreamState = 'connecting' | 'connected' | 'unavailable';


const MESSAGE_SWITCH_OFF = 'ニコニコ実況への接続はオフに設定されています。';
const MESSAGE_NOT_AVAILABLE = 'このチャンネルはニコニコ実況に対応していません。';
const MESSAGE_INFO_FAILED = 'ニコニコ実況の情報を取得できませんでした。';

// An outage that comes and goes would otherwise tell the viewer about every relapse.
const UNAVAILABLE_NOTICE_INTERVAL = 10 * 60;


/**
 * Read through a call because TypeScript keeps a property narrowed across await,
 * and would treat a second check of signal.aborted after an earlier one as impossible.
 */
function isAborted(signal: AbortSignal): boolean {
    return signal.aborted;
}


/**
 * Resolve after the given time, or at once when the signal is aborted.
 * The caller checks signal.aborted afterwards; the timer itself never outlives an abort.
 */
function wait(seconds: number, signal: AbortSignal): Promise<void> {
    return new Promise((resolve) => {
        if (signal.aborted === true) {
            resolve();
            return;
        }
        const on_abort = () => {
            window.clearTimeout(timeout_id);
            resolve();
        };
        const timeout_id = window.setTimeout(() => {
            signal.removeEventListener('abort', on_abort);
            resolve();
        }, seconds * 1000);
        signal.addEventListener('abort', on_abort, { once: true });
    });
}


/**
 * Live viewing: shows Niconico Jikkyo comments over the picture and in the comment list.
 *
 * Comments come from the KonomiTV server's relay over Server-Sent Events; the browser never talks to niconico itself.
 */
class LiveCommentManager implements PlayerManager {

    // ユーザー操作により DPlayer 側で画質が切り替わった際、この PlayerManager の再起動が必要かどうかを PlayerController に示す値
    public readonly restart_required_when_quality_switched = false;

    // DPlayer のインスタンス
    // 設計上コンストラクタ以降で変更すべきでないため readonly にしている
    private readonly player: DPlayer;

    // One controller per init() run. destroy() aborts it, which removes every listener of that run,
    // cancels its timers, and tells any init() still awaiting a request to give up. A fresh controller
    // per run means a late continuation of an old run can never act on the next run's state.
    private abort_controller: AbortController = new AbortController();

    // Comment stream from the KonomiTV server
    private eventsource: EventSource | null = null;

    /**
     * コンストラクタ
     * @param player DPlayer のインスタンス
     */
    constructor(player: DPlayer) {
        this.player = player;
    }


    /**
     * Start receiving comments when the channel has a jikkyo channel.
     */
    public async init(): Promise<void> {
        const channels_store = useChannelsStore();
        const player_store = usePlayerStore();
        const settings_store = useSettingsStore();

        this.abort_controller = new AbortController();
        const signal = this.abort_controller.signal;

        // Off means no request at all, so nothing can retry against niconico or the server.
        if (settings_store.settings.connect_to_niconico_jikkyo === false) {
            player_store.live_comment_init_failed_message = MESSAGE_SWITCH_OFF;
            console.log('[LiveCommentManager] Connection to Niconico Jikkyo is turned off.');
            return;
        }

        // The channel is fixed for the life of this run; a channel change destroys and re-inits.
        const channel_id = channels_store.channel.current.id;

        const session_info = await Channels.fetchJikkyoSessionInfo(channel_id);
        if (isAborted(signal) === true) return;
        if (session_info === null) {
            player_store.live_comment_init_failed_message = MESSAGE_INFO_FAILED;
            return;
        }
        if (session_info.is_available === false) {
            player_store.live_comment_init_failed_message = MESSAGE_NOT_AVAILABLE;
            return;
        }

        this.startReceiving(channel_id, signal);

        console.log('[LiveCommentManager] Initialized.');
    }


    /**
     * Subscribe to the server's comment stream for the channel.
     */
    private startReceiving(channel_id: string, signal: AbortSignal): void {
        const player_store = usePlayerStore();

        const eventsource = new EventSource(`${Utils.api_base_url}/channels/${channel_id}/jikkyo/comments`);
        this.eventsource = eventsource;

        // The server repeats the current state after every reconnection of the EventSource,
        // so acting only on a change is what keeps a notice from showing again each time.
        let last_state: JikkyoStreamState | null = null;
        let last_notice_time: number | null = null;

        // 受信したコメントを一時的に格納するバッファ (スロットル用)
        const comments_buffer: ICommentData[] = [];

        // スロットルを設定し、333ms 未満の間隔でイベントが発火しないようにする
        const emit_comments = throttle(() => {
            if (isAborted(signal) === true) return;
            if (Utils.isSafari() === false) {
                console.debug('[LiveCommentManager][CommentStream] Comments buffer length:', comments_buffer.length);
            }
            player_store.event_emitter.emit('CommentReceived', {
                is_initial_comments: false,
                comments: comments_buffer.slice(),
            });
            comments_buffer.length = 0;
        }, 333);
        signal.addEventListener('abort', () => emit_comments.cancel(), { once: true });

        eventsource.addEventListener('initial', (event: MessageEvent) => {
            const data: { comments: IJikkyoLiveComment[] } = JSON.parse(event.data);
            const comments = data.comments
                .filter((comment) => this.isMuted(comment) === false)
                .map((comment) => this.toCommentData(comment));
            player_store.event_emitter.emit('CommentReceived', {
                is_initial_comments: true,
                comments: comments,
            });
        }, { signal });

        eventsource.addEventListener('comments', async (event: MessageEvent) => {
            const data: { live: boolean, comments: IJikkyoLiveComment[] } = JSON.parse(event.data);

            const comments = data.comments.filter((comment) => this.isMuted(comment) === false);
            if (comments.length === 0) return;

            // Older comments (history or caught up after an interruption) belong to the list only;
            // drawing them now would put them over a picture they were not written about.
            if (data.live === false) {
                player_store.event_emitter.emit('CommentReceived', {
                    is_initial_comments: false,
                    comments: comments.map((comment) => this.toCommentData(comment)),
                });
                return;
            }

            // The picture lags the broadcast by about the buffered length; waiting for it makes
            // each comment appear with the scene it was written about.
            let buffered_end = 0;
            if (this.player.video.buffered.length >= 1) {
                buffered_end = this.player.video.buffered.end(0);
            }
            const comment_delay_time = Math.max(buffered_end - this.player.video.currentTime, 0);
            if (Utils.isSafari() === false) {
                console.debug(`[LiveCommentManager][CommentStream] Delay: ${comment_delay_time} sec.`);
            }
            await wait(comment_delay_time, signal);
            if (isAborted(signal) === true) return;

            for (const comment of comments) {
                comments_buffer.push(this.toCommentData(comment));
                if (this.player.video.paused === false) {
                    this.player.danmaku!.draw({
                        text: comment.text,
                        color: comment.color,
                        type: comment.type,
                        size: comment.size,
                    });
                }
            }
            emit_comments();
        }, { signal });

        eventsource.addEventListener('status', (event: MessageEvent) => {
            const data: { state: JikkyoStreamState, detail: string } = JSON.parse(event.data);
            if (data.state === last_state) return;
            last_state = data.state;
            console.log(`[LiveCommentManager][CommentStream] State: ${data.state} ${data.detail}`);

            if (data.state === 'unavailable') {
                const now = Utils.time();
                if ((last_notice_time === null || now - last_notice_time >= UNAVAILABLE_NOTICE_INTERVAL) &&
                    this.player.template.notice.textContent!.includes('再起動しています…') === false) {
                    this.player.notice(data.detail, undefined, undefined, '#FF6F6A');
                    last_notice_time = now;
                }
                player_store.live_comment_init_failed_message = data.detail;
            } else if (data.state === 'connected') {
                player_store.live_comment_init_failed_message = null;
            }
        }, { signal });

        eventsource.addEventListener('error', () => {
            // While CONNECTING the browser reconnects by itself and the server re-sends the state,
            // so there is nothing to show. CLOSED means the server refused the request; retrying
            // a refused request would only repeat the refusal.
            if (eventsource.readyState === EventSource.CLOSED) {
                console.error('[LiveCommentManager][CommentStream] The server refused the comment stream.');
                player_store.live_comment_init_failed_message = 'コメントの受信に失敗しました。';
                eventsource.close();
                if (this.eventsource === eventsource) {
                    this.eventsource = null;
                }
            } else {
                console.warn('[LiveCommentManager][CommentStream] Connection lost, the browser is reconnecting.');
            }
        }, { signal });
    }


    private isMuted(comment: IJikkyoLiveComment): boolean {
        return CommentUtils.isMutedComment(comment.text, comment.user_id, comment.color, comment.type, comment.size, null);
    }


    private toCommentData(comment: IJikkyoLiveComment): ICommentData {
        return {
            id: comment.no,
            text: comment.text,
            time: Utils.apply28HourClock(dayjs(comment.at * 1000).format('HH:mm:ss')),
            user_id: comment.user_id,
            premium: null,
        };
    }


    public async destroy(): Promise<void> {
        const player_store = usePlayerStore();

        // Removes every listener of this run, cancels its waits and stops an init() still in progress.
        this.abort_controller.abort();

        if (this.eventsource !== null) {
            this.eventsource.close();
            this.eventsource = null;
        }

        // 初期化に失敗した際のエラーメッセージを削除
        player_store.live_comment_init_failed_message = null;

        console.log('[LiveCommentManager] Destroyed.');
    }
}

export default LiveCommentManager;
