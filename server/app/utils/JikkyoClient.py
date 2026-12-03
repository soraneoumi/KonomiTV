
# Type Hints を指定できるように
# ref: https://stackoverflow.com/a/33533514/17124142
from __future__ import annotations

import json
from typing import Any, ClassVar

from app import schemas
from app.constants import JIKKYO_CHANNELS_PATH


class JikkyoClient:
    """ ニコニコ実況関連のクライアント実装 """

    # 実況チャンネル ID とサービス ID (SID)・ネットワーク ID (NID) の対照表
    ## NicoJK の jkch.sh.txt (https://github.com/xtne6f/NicoJK/blob/master/jkch.sh.txt) をベースに、情報更新の上で JSON に変換したもの
    with open(JIKKYO_CHANNELS_PATH, encoding='utf-8') as file:
        JIKKYO_CHANNELS: ClassVar[list[dict[str, Any]]] = json.load(file)

    # 旧来の実況チャンネル ID とニコニコチャンネル ID のマッピング
    ## 現在アクティブ (実況可能) なニコニコ実況チャンネルがここに記載されている
    ## A channel mapped to None has no niconico channel, so it has no live comments
    JIKKYO_CHANNEL_ID_MAP: ClassVar[dict[str, str | None]] = {
        'jk1': 'ch2646436',
        'jk2': 'ch2646437',
        'jk4': 'ch2646438',
        'jk5': 'ch2646439',
        'jk6': 'ch2646440',
        'jk7': 'ch2646441',
        'jk8': 'ch2646442',
        'jk9': 'ch2646485',
        'jk10': None,
        'jk11': None,
        'jk12': None,
        'jk13': None,
        'jk14': None,
        'jk101': 'ch2647992',
        'jk103': None,
        'jk141': None,
        'jk151': None,
        'jk161': None,
        'jk171': None,
        'jk181': None,
        'jk191': None,
        'jk192': None,
        'jk193': None,
        'jk200': None,
        'jk201': None,
        'jk211': 'ch2646846',
        'jk222': None,
        'jk236': None,
        'jk252': None,
        'jk260': None,
        'jk263': None,
        'jk265': None,
        'jk333': None,
    }

    def __init__(self, network_id: int, service_id: int) -> None:
        """
        ニコニコ実況クライアントを初期化する

        Args:
            network_id (int): チャンネルのネットワーク ID
            service_id (int): チャンネルのサービス ID
        """

        self.network_id: int = network_id
        self.service_id: int = service_id

        # ネットワーク ID + サービス ID に対応する実況チャンネル ID (ex: jk101) を取得
        self.jikkyo_id: str | None = self.__getJikkyoChannelID()

        # 実況チャンネル ID に対応するニコニコチャンネル ID を取得する
        if (self.jikkyo_id in JikkyoClient.JIKKYO_CHANNEL_ID_MAP) and \
           (JikkyoClient.JIKKYO_CHANNEL_ID_MAP[self.jikkyo_id] is not None):
            self.nicochannel_id: str | None = JikkyoClient.JIKKYO_CHANNEL_ID_MAP[self.jikkyo_id]
        else:
            self.nicochannel_id: str | None = None


    def __getJikkyoChannelID(self) -> str | None:
        """
        ネットワーク ID + サービス ID に対応する実況チャンネル ID (ex: jk101) を取得する
        対応する実況チャンネル ID が存在しない場合は None を返す

        Returns:
            str | None: 実況チャンネル ID (対応するニコニコ実況チャンネルが存在しない場合は None を返す)
        """

        # ネットワーク ID + サービス ID に対応する実況チャンネル ID を特定する
        for jikkyo_channel in JikkyoClient.JIKKYO_CHANNELS:

            # マッチ条件が複雑すぎるので、絞り込みのための関数を定義する
            def match() -> bool:

                # jikkyo_channels.json に定義されている NID と SID
                jikkyo_network_id = jikkyo_channel['network_id']
                jikkyo_service_id = int(jikkyo_channel['service_id'], 0)  # 16進数の文字列を数値に変換

                # NID と SID が一致する
                # BS・CS の場合はこれだけで OK
                if self.network_id == jikkyo_network_id and self.service_id == jikkyo_service_id:
                    return True

                # NID が地上波の ID 範囲 (0x7880 ～ 0x7fef) で、かつ jikkyo_channels.json 記載の NID が 15（地上波）であれば
                # jikkyo_channels.json 記載の地上波の NID はなぜか 15 で固定なので、地上波で絞り込めたら後はサービス ID のみで特定する
                if 0x7880 <= self.network_id <= 0x7fef and jikkyo_network_id == 15:

                    # サービス ID が一致する
                    if self.service_id == jikkyo_service_id:
                        return True

                    # サブチャンネル用で、jikkyo_channels.json にはサブチャンネルは定義されていないため必要
                    # 地上波の場合はサービス ID は別チャンネルと隣合わせにならないようになっているはず
                    # 地上波のサブチャンネルはおそらく最大3つなのでこれでカバーしきれるはず

                    # 1つ前のサービス ID なら一致する
                    # たとえば SID が 1025 (NHK総合2・東京) の場合、1つ前の 1024 (NHK総合1・東京) であれば定義があるので一致する
                    if self.service_id - 1 == jikkyo_service_id:
                        return True

                    # 2つ前のサービス ID なら一致する
                    # たとえば SID が 1034 (NHKEテレ3東京) の場合、2つ前の 1032 (NHKEテレ1東京) であれば定義があるので一致する
                    if self.service_id - 2 == jikkyo_service_id:
                        return True

                # ここまでの条件に一致しなかったら False を返す
                # CATV・SKY・BS4K は実況チャンネル/コミュニティ自体が存在しない
                return False

            # 上記の条件に一致し、かつ実況チャンネル ID が存在する場合のみ
            # -1 は対応するニコニコ実況チャンネルが存在しないことを示す
            if match() and jikkyo_channel['jikkyo_id'] != -1:
                jikkyo_id = 'jk' + str(jikkyo_channel['jikkyo_id'])

                # さらに対照表に存在するかをチェックする
                # jikkyo_channels.json には現在は存在しない実況チャンネルの ID (ex: jk256) が含まれているため
                if jikkyo_id in JikkyoClient.JIKKYO_CHANNEL_ID_MAP:
                    return jikkyo_id

        # 実況チャンネル ID が取得できていなければ None を返す
        return None


    def fetchSessionInfo(self) -> schemas.JikkyoSessionInfo:
        """
        Tell the browser whether live comments exist for this channel.
        Comments are received through the server's relay (NicoliveCommentStream), so this needs no request to niconico.

        Returns:
            schemas.JikkyoSessionInfo: ニコニコ実況のセッション情報
        """

        # ネットワーク ID + サービス ID に対応するニコニコ実況チャンネルがない場合
        ## 実況チャンネルが昔から存在しない CS や、2020年12月のニコニコ実況リニューアルで廃止された BS スカパーのチャンネルなどが該当
        return schemas.JikkyoSessionInfo(is_available = self.nicochannel_id is not None)
