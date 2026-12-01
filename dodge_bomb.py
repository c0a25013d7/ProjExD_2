import math
import os
import random
import sys
import time

import pygame as pg

WIDTH, HEIGHT = 1100, 650
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, 5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (5, 0)
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(rct: pg.Rect) -> tuple[bool, bool]:
    """
    引数:こうかとんRectかばくだんRect
    戻り値:タプル（横方向判定結果,縦方向判定結果）
    画面内ならTrue,画面外ならFalse
    """
    yoko, tate = True, True
    if rct.left < 0 or WIDTH < rct.right:  # 横方向判定
        yoko = False
    if rct.top < 0 or HEIGHT < rct.bottom:  # 縦方向判定
        tate = False
    return yoko, tate


def gameover(screen: pg.Surface) -> None:
    """
    引数:画面Surface
    ブラックアウトし，泣いているこうかとんとGame Overを5秒間表示する
    """
    black = pg.Surface((WIDTH, HEIGHT))  # 黒い矩形用のSurface
    pg.draw.rect(black, (0, 0, 0), (0, 0, WIDTH, HEIGHT))
    black.set_alpha(200)  # 透明度設定

    font = pg.font.Font(None, 100)
    txt = font.render("Game Over", True, (255, 255, 255))
    txt_rct = txt.get_rect(center=(WIDTH // 2, HEIGHT // 2))
    black.blit(txt, txt_rct)

    cry_img = pg.image.load("fig/8.png")  # 泣いているこうかとん
    for x in (txt_rct.left - 80, txt_rct.right + 80):  # 文字の左右に配置
        black.blit(cry_img, cry_img.get_rect(center=(x, HEIGHT // 2)))

    screen.blit(black, (0, 0))
    pg.display.update()
    time.sleep(5)


def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    戻り値:拡大していく爆弾Surfaceのリストと加速度のリストのタプル
    """
    bb_imgs = []
    for r in range(1, 11):
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r)
        bb_img.set_colorkey((0, 0, 0))
        bb_imgs.append(bb_img)
    bb_accs = [a for a in range(1, 11)]
    return bb_imgs, bb_accs


def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """
    戻り値:移動量タプルをキー，rotozoomしたこうかとんSurfaceを値とする辞書
    """
    kk_img = pg.image.load("fig/3.png")  # 左向き
    kk_img_r = pg.transform.flip(kk_img, True, False)  # 右向き
    kk_dict = {
        (0, 0): pg.transform.rotozoom(kk_img, 0, 0.9),  # キー押下がない場合
        (+5, 0): pg.transform.rotozoom(kk_img_r, 0, 0.9),  # 右
        (+5, -5): pg.transform.rotozoom(kk_img_r, 45, 0.9),  # 右上
        (0, -5): pg.transform.rotozoom(kk_img_r, 90, 0.9),  # 上
        (-5, -5): pg.transform.rotozoom(kk_img, -45, 0.9),  # 左上
        (-5, 0): pg.transform.rotozoom(kk_img, 0, 0.9),  # 左
        (-5, +5): pg.transform.rotozoom(kk_img, 45, 0.9),  # 左下
        (0, +5): pg.transform.rotozoom(kk_img_r, -90, 0.9),  # 下
        (+5, +5): pg.transform.rotozoom(kk_img_r, -45, 0.9),  # 右下
    }
    return kk_dict


def calc_orientation(org: pg.Rect, dst: pg.Rect,
                     current_xy: tuple[float, float]) -> tuple[float, float]:
    """
    引数:爆弾Rect，こうかとんRect，現在の速度ベクトル
    戻り値:こうかとんに向かう速度ベクトル(ノルムは√50)
    距離が300未満の場合は現在の速度ベクトルをそのまま返す(慣性)
    """
    dx, dy = dst.centerx - org.centerx, dst.centery - org.centery
    norm = math.hypot(dx, dy)
    if norm < 300:  # 近すぎる場合は慣性で移動
        return current_xy
    scale = math.sqrt(50) / norm  # ノルムが√50になるよう正規化
    return dx * scale, dy * scale


def main():
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")
    kk_imgs = get_kk_imgs()
    kk_img = kk_imgs[(0, 0)]
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200
    bb_imgs, bb_accs = init_bb_imgs()
    bb_img = bb_imgs[0]
    bb_rct = bb_img.get_rect()  # 爆弾のRectを取得
    bb_rct.centerx = random.randint(0, WIDTH)  # 爆弾の初期横位置
    bb_rct.centery = random.randint(0, HEIGHT)  # 爆弾の初期縦位置
    vx, vy = +5, +5  # 爆弾の速度
    coasting = False  # 慣性移動中かどうか
    clock = pg.time.Clock()
    tmr = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return

        if kk_rct.colliderect(bb_rct):  # こうかとんと爆弾が重なったら
            gameover(screen)
            return
        screen.blit(bg_img, [0, 0])

        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        for key, mv in DELTA.items():
            if key_lst[key]:
                sum_mv[0] += mv[0]  # 横
                sum_mv[1] += mv[1]  # 縦
        kk_rct.move_ip(sum_mv)
        if not all(check_bound(kk_rct)):  # こうかとんが画面外に出たら
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])  # 逆方向に移動する
        kk_img = kk_imgs[tuple(sum_mv)]  # 移動方向に応じた画像
        screen.blit(kk_img, kk_rct)

        stage = min(tmr // 500, 9)  # 時間に応じた段階
        bb_img = bb_imgs[stage]
        center = bb_rct.center  # 拡大前の中心を保存
        bb_rct.width = bb_img.get_rect().width  # 大きさ変更をRectに反映
        bb_rct.height = bb_img.get_rect().height
        bb_rct.center = center  # 中心を元に戻す
        if not coasting:
            new_xy = calc_orientation(bb_rct, kk_rct, (vx, vy))  # 追従方向
            coasting = new_xy == (vx, vy)  # 慣性になったら壁に当たるまで直進
            vx, vy = new_xy
        avx = vx * bb_accs[stage]
        avy = vy * bb_accs[stage]
        bb_rct.move_ip(avx, avy)  # 爆弾の移動
        yoko, tate = check_bound(bb_rct)
        if not yoko:  # 横方向のはみ出し判定
            vx *= -1
            coasting = False  # 壁に当たったら追従再開
        if not tate:  # 縦方向のはみ出し判定
            vy *= -1
            coasting = False
        screen.blit(bb_img, bb_rct)  # 爆弾の描画
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()