"""The camera: round the table, and which place the mouse is over."""

from vukery.testing import expect

from vukery_pg.camera import HIGHEST, LOWEST, Camera

SIZE = (800, 600)


def _rounded(place):
    return tuple(round(value, 3) for value in place)


def describe_the_camera():
    def it_sees_its_target_in_the_middle_of_the_window():
        camera = Camera(target=(0.3, 0.8, 0.0), yaw=30, pitch=40)
        expect(_rounded(camera.on(400, 300, SIZE))).to_equal((0.3, 0.4))

    def it_sees_up_the_table_toward_the_top_of_the_window():
        camera = Camera()
        lower, higher = camera.on(400, 200, SIZE), camera.on(400, 400, SIZE)
        expect(higher[1] > lower[1]).to_be(True)

    def it_sees_the_right_of_the_table_on_the_right_from_the_front():
        camera = Camera()
        expect(camera.on(600, 300, SIZE)[0] > 0.5).to_be(True)

    def it_sees_the_whole_table_from_straight_above():
        camera = Camera()
        camera.top_down()
        expect(_rounded(camera.on(400, 300, SIZE))).to_equal((0.5, 0.5))

    def it_finds_a_place_on_a_level_up():
        camera = Camera(target=(0.5, 1.0, 0.12))
        expect(_rounded(camera.on(400, 300, SIZE, height=0.12))).to_equal((0.5, 0.5))

    def it_finds_no_place_looking_away_from_the_playfield():
        camera = Camera(pitch=LOWEST)
        expect(camera.on(400, 600, SIZE)).to_be(None)        # over the horizon

    def it_never_goes_under_the_table_or_quite_overhead():
        camera = Camera()
        camera.orbit(0, 500)
        expect(camera.pitch).to_equal(HIGHEST)
        camera.orbit(0, -500)
        expect(camera.pitch).to_equal(LOWEST)

    def it_pans_along_the_table_and_keeps_its_target_on_it():
        camera = Camera(yaw=90)
        camera.pan(0.0, 0.2)                # looking across, ahead is to the right
        expect(_rounded(camera.target)).to_equal((0.7, 1.0, 0.0))
        camera.pan(0.0, 5.0)
        expect(camera.target[0]).to_equal(1.0)

    def it_zooms_only_so_far():
        camera = Camera()
        camera.zoom(0.001)
        expect(camera.distance).to_equal(0.4)
