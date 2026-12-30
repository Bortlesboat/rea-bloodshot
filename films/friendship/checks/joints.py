"""Vector scene handler for the editable Rea Video renderer.

The same timed joints are used by the two *directed* performances. This route
draws in the image plane using the generated renderer's OpenCV toolkit. It
never decodes a source frame or uses the Bloodshot drawing as a texture.
"""
import json
from math import cos, sin, atan2, pi, hypot, degrees

import cv2 as cv
import numpy as np


# Mouth radius, sole radius, enamel, hardware, sole, and bar width
METAL = [
    (34.5, 47.5, 0xbcb9b1, 0x8f8b85, 0xbcb8b1, 5.6),
    (51.5, 57, 0xf02020, 0xdd1e18, 0xe6271a, 9.1),
    (48, 58, 0x468be3, 0x3572c4, 0x3069ac, 8.0),
    (27, 31, 0x73d9fe, 0x77b7d8, 0x7dcfef, 5.2),
    (42, 54, 0xec90ce, 0xd17cbc, 0xe982c6, 8.7),
    (36, 48, 0xf22820, 0xe33426, 0xf54a39, 6.3),
    (34, 49, 0x33d628, 0x2ab324, 0x41e432, 6.3),
]
FLOOR = [573, 581, 566, 577, 580, 557, 563]
WHITE = (255, 255, 255)


def color(code, light=1):
    return tuple(int(min(255, ((code >> offset) & 255) * light)) for offset in (0, 8, 16))


def lerp(a, b, f):
    return tuple(int(x + (y - x) * f) for x, y in zip(a, b))


def v(x, y):
    return np.array([x, y], dtype=np.float64)


def normal(vec):
    return v(-vec[1], vec[0]) / max(0.001, hypot(*vec))


class Drawing:
    def __init__(self, base, spec):
        cv.setNumThreads(1)
        self.w, self.h = spec["size"]
        self.s = self.w / 1600
        self.clock = np.array(json.loads((base / "poses.json").read_text()))
        if self.clock.shape != (766, 4, 74) or not np.isfinite(self.clock).all():
            raise ValueError("invalid pose sheet")
        self.paths = [[np.array(p, np.float64) for p in glyph]
                      for glyph in json.loads((base / "paths.json").read_text())]
        stage = json.loads((base / "set.json").read_text())
        x, y = stage["x"], stage["y"]
        swatches = np.array(stage["swatches"], np.float32).reshape(len(y), len(x), 3)
        # Interpolate a continuous cyclorama in linear light using studio
        # meter readings. Keep the small type as paths, never as an image.
        ix = np.interp(np.arange(self.w) / self.s, x, np.arange(len(x))).astype(np.float32)
        iy = np.interp(np.arange(self.h) / self.s, y, np.arange(len(y))).astype(np.float32)
        ground = cv.remap((swatches[:, :, ::-1] / 255.0)**2.2, *np.meshgrid(ix, iy),
                          cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE)
        self.ground = np.clip(np.maximum(0, ground)**(1/2.2)*255+0.5, 0, 255).astype('uint8')
        # Compensate the RGB to limited-range BT.709 round trip in
        # the flat background independently from the painted silhouettes.
        cv.add(self.ground, (1., 1., 1.), dst=self.ground)
        self.previous = None
        self.cached = None
        self.words = [[self.ints(path) for path in group] for group in self.paths]
        self.ivy = self.paths[1]
        for x0 in [282, 508, 744, 1016, 1259]:
            self.haze(self.ground, v(x0+54, 568), 89, 3.8, (61, 38, 27), 0.24)

    def ints(self, q):
        return np.rint(np.asarray(q) * (self.s*16)).astype(np.int32)

    def disc(self, img, p, w, h, c, a=0):
        cv.ellipse(img, tuple(self.ints(p)), (max(1, round(w*self.s*16)), max(1, round(h*self.s*16))),
                   degrees(a), 0, 360, c, -1, cv.LINE_AA, 4)

    def line(self, img, p, q, width, c):
        cv.line(img, tuple(self.ints(p)), tuple(self.ints(q)), c, max(1, round(width*self.s)), cv.LINE_AA, 4)

    def shape(self, img, points, c):
        cv.fillConvexPoly(img, self.ints(points), c, cv.LINE_AA, 4)

    def haze(self, img, p, w, h, rgb, alpha):
        if alpha <= 0.001:
            return
        (x, y), dx, dy = p*self.s, w*self.s, h*self.s
        x0, x1 = max(0, int(x-dx)), min(self.w, int(x+dx)+1)
        y0, y1 = max(0, int(y-dy)), min(self.h, int(y+dy)+1)
        if x1 <= x0 or y1 <= y0:
            return
        r = ((np.arange(x0, x1, dtype=np.float32)-x)/dx)**2
        r = r[None, :] + ((np.arange(y0, y1, dtype=np.float32)[:, None]-y)/dy)**2
        weight = (np.exp(-4.75*r) * alpha).astype(np.float32)[..., None]
        dst = img[y0:y1, x0:x1]
        dst[:] = np.clip(dst + (np.float32(rgb)-dst)*weight + 0.5, 0, 255)

    def text(self, dst, top, exposure):
        c = color(0x0c0c0f, exposure)
        for j, paths in enumerate(self.words):
            if j == 5 and exposure < .16:
                continue
            if j == 1:
                if top > 567.5:
                    self.line(dst, v(445, 569.7), v(575, 569.7), 1.2, c)
                    continue
                z = (570.25-top)/104.63
                paths = [self.ints((p-(510, 570.25))*(1+1.55*(1-z)**2, z)+(510, 570.25))
                         for p in self.ivy]
            cv.fillPoly(dst, paths, c, cv.LINE_AA, 4)

    def spring(self, dst, a, b, radius, d):
        side = normal(b-a)*radius
        self.line(dst, a, b, radius*1.3, color(0x4a4848, d))
        count = max(6, round(hypot(*(b-a))/2.5))
        for i in range(count):
            p = a+(b-a)*i/count
            self.line(dst, p+side, p-side+(b-a)*0.95/count, 0.9, color(0xc5c3be, d))

    def link(self, dst, start, end, w, code, d, spread, spring):
        side = normal(end-start)
        for sign in (-1, 1):
            u, f = side*spread*sign, 1 if sign == 1 else 0.84
            p, q = start+u, end+u
            self.line(dst, p, q, w*1.04, color(code, f*d*0.62))
            self.line(dst, p-side*w*0.13, q-side*w*0.13, w*0.70, color(code, f*d))
            self.line(dst, p-side*w*0.36, q-side*w*0.36, 0.75, color(code, f*d*1.41))
        for p in (start, end):
            self.line(dst, p-side*spread, p+side*spread, w, color(code, 0.77*d))
            for sign in (-1, 1):
                q = p+side*spread*sign
                self.disc(dst, q, w*0.40, w*0.40, color(0x403f40, d))
                self.disc(dst, q-v(0.4, 0.5), w*0.23, w*0.24, color(0xd0d1d3, d))
        if spring:
            self.spring(dst, start+(end-start)*0.20-side*spread, start+(end-start)*0.56+side*spread, w*0.37, d)

    def lamp(self, img, a, index, d, hot):
        r, sole, shade, metal, foot, width = METAL[index]
        base, hinge, head = a[1:3], a[4:6], a[6:8]
        roll, yaw, pitch = a[3], a[8], a[9]
        direct = v(sin(yaw)*cos(pitch), sin(pitch))
        front = cos(yaw)*cos(pitch)
        angle = atan2(direct[1], direct[0])
        along = v(cos(angle), sin(angle))
        cross = v(-along[1], along[0])
        back = head-direct*r*0.88
        aperture = head+direct*r*0.80
        root = back+v(0, r*0.57)
        if index == 0:
            tilt = max(0, sin(pitch))
            root = head+v(-sin(yaw)*(16+18*tilt), 31-53*tilt+5.9*min(0, sin(pitch)))
        elif index == 3:
            root = head-direct*r*.25+v(0, r*.89)
        elif index == 4:
            root = head-direct*r*.52+v(0, r*.94)
        u, up = v(cos(roll), sin(roll)), v(sin(roll), -cos(roll))
        height = [17, 18, 23, 14, 22, 16, 17][index]
        post = base+up*(height+14)
        edge = [0x6b6861, 0xb3160f, 0x0c1938, 0x87adb7, 0x95cb37, 0xe5e7e4, 0x3ac429][index]
        c1 = base+up*(height*0.25)
        c2 = base+up*(height*0.72)
        self.disc(img, c1, sole, height*0.27, color(edge, d*.85), roll)
        self.shape(img, [c1-sole*u, c2-u*sole*.89, c2+u*sole*.89, c1+sole*u], color(foot, d*.79))
        self.disc(img, c2, sole*.91, height*.315, color(foot, d), roll)
        self.disc(img, c2-sole*u*.14, 0.54*sole, 0.19*height, color(foot, d*1.09), roll)
        self.disc(img, c2-sole*u*.24+up, 0.18*sole, 0.84, color(0xffffff, d*.89), roll)
        self.line(img, c2+up*2, post, width*1.29, color(metal, d*.76))
        self.line(img, c2+up*2-u*1.9, post-u*1.9, 1.35, color(metal, d*1.23))
        # A separate polished edge and bevel catch the key as the base rolls.
        self.disc(img, c2+up*1.25-u*5, .57*sole, .145*height, color(foot, d*1.11), roll)
        self.disc(img, c2+up*2.05-u*6, .35*sole, .086*height, color(foot, d*1.18), roll)
        self.disc(img, c2+up*1.87-u*.39*sole, .16*sole, .86, color(0xfff8f1, d*.93), roll)
        if index == 0:
            for j in range(3):
                pos = c2+up*(4.5+j*4.5)
                self.disc(img, pos, 7-j, 1.95, color(0x969189, d), roll)
                self.disc(img, pos+up*.9, 6-j, .89, color(0xece7db, d), roll)
        self.disc(img, post-up*5, width*1.2, width*.48, color(metal, d*1.3), roll)
        # The white lamp swivels about its front pin. Sweep the opposite
        # rail around that pin and project its span into the viewing plane.
        span = width * (1.44 + .51 * abs(front) if index == 0 else 1.32)
        rod = normal(hinge - post) * span if index == 0 else v(0, 0)
        self.link(img, post + rod, hinge, width, metal, d, span, True)
        self.link(img, hinge, root, width*.83, metal, d, span*.97 if index == 0 else width*1.04, index != 0)
        if index == 0:
            side = normal(root-hinge)*span
            shoulder = hinge + (root-hinge)*.27
            self.shape(img, [hinge-rod, shoulder-side, hinge+rod], color(metal, .95*d))
            self.spring(img, shoulder-side, shoulder+side, 1.86, d)
            self.line(img, root-side, root+side, 4.76, color(0x757673, d))
        if index == 4:
            elbow = post - normal(hinge - post) * 20
            self.line(img, post, elbow, width*.97, color(0x7f9834, d))
            self.line(img, elbow, hinge-v(9, -8), width*.68, color(0xe076b4, d))
            self.spring(img, elbow + v(4, -3), hinge - v(12, -10), 2.0, d)
            self.disc(img, elbow, 5, 5, color(0x9dba51, d))
        joint = [0x777570, 0x971612, 0x191e23, 0x95afbb, 0x99ac4c, 0x887777, 0x3477c6][index]
        for p in (hinge, root):
            size = width * (2.05 if index == 4 else 0.78)
            self.disc(img, p, size, size, color(joint, d))
            self.disc(img, p, width*.38, width*.38, color(0x3b3833, d))
            self.disc(img, p-v(0.3, 0.5), width*.2, width*.2, color(0xd8d5cd, d))
        self.line(img, root, back, width*.76, color(0x8b8983, d))

        # Turned cone as a stack of overlapping foreshortened sections. This
        # route uses a painted profile. The other route shades a 3D mesh.
        coeff = np.array([0.30, 0.30, 0.33, 0.51, 0.78, 0.95, 1.0])
        if index in (5, 6):
            coeff = np.array([0.31, 0.42, 0.46, 0.68, 0.91, 0.99, 1.0])
        if index == 3:
            coeff = np.array([0.20, 0.59, 0.71, 0.80, 0.88, 0.96, 1.0])
        if index in (1, 2):
            coeff = np.array([0.30, 0.39, 0.42, 0.55, 0.79, 0.95, 1.0])
        centers = [head+direct*z*r for z in (-1.21, -1.0, -0.65, -0.19, 0.2, 0.56, 0.8)]
        # The outline is made from profile tangents and the elliptical lip.
        # Analytic studio highlights are evaluated inside that silhouette only.
        reach = 2.0*r
        x0 = max(0, int((head[0]-reach)*self.s))
        y0 = max(0, int((head[1]-reach)*self.s))
        x1 = min(self.w, int((head[0]+reach)*self.s))
        y1 = min(self.h, int((head[1]+reach)*self.s))
        if x1 <= x0 or y1 <= y0:
            return
        mask = np.zeros((y1-y0, x1-x0), np.uint8)
        zero = v(x0/self.s, y0/self.s)
        for j in range(6):
            p, q = centers[j]-zero, centers[j+1]-zero
            r0, r1 = coeff[j:j+2]*r
            self.shape(mask, [p-cross*r0, q-cross*r1, q+cross*r1, p+cross*r0], 255)
        for p, w in zip(centers, coeff):
            self.disc(mask, p-zero, r*w*abs(front), r*w, 255, angle)
        yy = (np.arange(y0, y1, dtype=np.float32)/self.s-head[1])/r
        xx = (np.arange(x0, x1, dtype=np.float32)/self.s-head[0])/r
        axial = xx[None, :]*along[0]+yy[:, None]*along[1]
        side = xx[None, :]*cross[0]+yy[:, None]*cross[1]
        axial = axial.astype(np.float32)
        side = side.astype(np.float32)
        w = np.maximum(.38, .715+.36*axial)
        h = side/w
        grad = np.clip(.90-.27*side*cross[1]/w-.08*h**2+.08*axial, .42, 1.12)
        spec = .24*np.exp(-3.5*(axial-.23)**2-30*(h+.49*cross[1])**2)
        spec += .28*np.exp(-18*(xx[None, :]+.23)**2-49*(yy[:, None]+.61)**2)
        spec += .054*np.exp(-14*(axial-.70)**2)
        spec += (.61 if index == 0 else .40)*np.exp(-54*(axial-.429)**2-167*(h+.336*cross[1])**2)
        spec += .26*np.exp(-32*(axial+.29)**2-213*(h+.315*cross[1])**2)
        dst = img[y0:y1, x0:x1]
        fg = grad[:, :, None]*np.float32(color(shade))+spec[:, :, None]*np.float32(WHITE)
        alpha = mask[:, :, None].astype(np.float32)*(1/255.)
        dst[:] = np.clip(dst*(1-alpha)+alpha*d*np.minimum(fg, 255)+.5, 0, 255)
        if front > .001:
            self.disc(img, aperture, r*front, r, color(shade, .93*d), angle)
            light = (214, 219, 220)
            for k, power in ((.935, .87), (.90, .95), (.845, .986), (.76, 1.0)):
                self.disc(img, aperture, r*k*front, r*k, tuple(int(c*hot*power) for c in light), angle)
            lens = .61 if index == 3 else .34 if index == 4 else .405
            bulb = aperture - along*r*min(0.42*front, hypot(*direct)*.41)
            self.disc(img, bulb, min(front*.46, lens)*r if index != 3 else min(front*.46+front**12*.15, lens)*r, r*lens,
                      color(0xfffefe, hot), angle)
            if front > .81:
                self.haze(img, bulb, r*.86, r*.82, (248, 251, 255), .28*hot)
            if index == 4:
                for offset in (-1, 1):
                    self.disc(img, bulb+along*r*0.128*offset*front, .073*r*front, .17*r,
                              color(0xccc7c1, hot), angle-.11)
                for z in range(12):
                    x = z*pi/6
                    center = aperture + along*front*r*.47*cos(x) + cross*r*.47*sin(x)
                    self.disc(img, center, 1.3, 1.1, color(0xb08fa8, hot))
        else:
            rear = centers[0]
            self.disc(img, rear, -r*.28*front, r*.28, color(shade, d*.76), angle)
            self.disc(img, rear, -r*.15*front, r*.15, color(0x736e6c, d), angle)
            self.disc(img, rear, -r*.073*front, r*.073, color(0xb3b2b2, d), angle)
        if abs(front) < 0.84:
            for u0 in (-.8, -.36, .05, .51, .9):
                offset = cross*(r*coeff[1]*u0)
                p = centers[1]+offset
                self.line(img, p, p+direct*r*.20, 1.32, color(0xe6e0d6, d))

    def afterlight(self, poses, hot):
        # The switches are open. First the filament goes amber, then the
        # envelope drops to a much dimmer red. No metal is lit by the key.
        img = np.zeros_like(self.ground)
        warm = hot > .5
        if warm:
            self.haze(img, v(461, 591), 722, 34, (21, 15, 12), .99)
            self.haze(img, v(489, 610), 1140, 103, (13, 8, 5), .34)
        for index, a in enumerate(poses):
            r = METAL[index][0]
            x, y, yaw, pitch = a[6:10]
            p = v(x, y) + v(sin(yaw)*cos(pitch), sin(pitch))*.80*r
            w = max(.02, cos(yaw)*cos(pitch))
            r0 = r * [.96, .942, .92, .948, .951, .94, .93][index]
            r1 = r * [.40, .43, .418, .62, .35, .425, .41][index]
            for size, gain in ((1, .86), (.94, .97), (.76, 1.0), (.57, 1.035)):
                self.disc(img, p, w*r0*size, r0*size, color(0x402217 if warm else 0x1e0503, gain))
            for size, gain in ((1.05, .56), (1, .75), (.9, .83), (.78, .89),
                               (.67, .93), (.48, .97), (.32, .99), (.16, 1)):
                self.disc(img, p, w*r1*size, r1*size,
                          color(0xb06c27 if warm else 0x5e1e20, gain if warm else gain**2.4))
            if index == 4:
                for d in (-1, 1):
                    self.disc(img, p+v(d*.13, 0)*r, .077*r, .162*r, color(0x622f12 if warm else 0x240504), -.1)
        return img

    def pool(self, img, dim):
        # Low-angle wash. The footprint spreads across the floor towards
        # the camera. Evaluate the envelope once and reuse it during holds.
        if not hasattr(self, "floor_light"):
            y = np.arange(round(545*self.s), self.h, dtype=np.float32)[:, None] / self.s
            x = np.arange(self.w, dtype=np.float32)[None, :] / self.s
            depth = [545, 565, 574, 579, 584, 589, 596, 604, 616, 635, 655, 705, 755, 808, 901]
            width = np.interp(y, depth, [288, 290, 292, 308, 329, 355, 398, 464, 622, 822, 1073,
                                         1490, 1730, 2300, 3310]).astype(np.float32)
            peak = np.interp(y, depth, [0, 4, 19, 48, 84, 97, 89, 79, 61, 42, 32, 19, 13, 9, 7.5]).astype(np.float32)
            c = peak * np.exp2(-((x-473)/width)**2 * np.where(x < 473, 1.21, 1).astype(np.float32))
            toe = np.minimum(1, c/9)
            energy = np.stack([1.183*c+7.8*toe, c, .874*c-1.76*toe], axis=-1)
            day = (176-.011*x - .0933*np.clip(y-620, 0, 150) - .0238*np.clip(y-770, 0, 130) + .212*c)
            ambient = np.stack([1.238*day+2.8, day, .869*day], axis=-1)
            self.floor_light = energy**2, ambient**2, np.clip((y-548)/34, 0, 1), np.clip((y-614)/41, 0, 1)
        energy, daylight, top, bottom = self.floor_light
        patch = img[-energy.shape[0]:]
        weight = (top*(1-dim*bottom))[..., None]
        mix = np.sqrt(energy*(1-dim**2) + daylight*dim**2)
        patch[:] = np.clip(patch*(1-weight)+weight*mix+.5, 0, 255)

    def paint(self, row, i):
        frame_number = i
        top, dim, hot, entry = row[:4]
        poses = row[4:].reshape(7, 10)
        if entry <= 0 or hot <= 0:
            return np.zeros_like(self.ground)
        if hot < 1:
            return self.afterlight(poses, hot)
        if dim >= 0.999999:
            img = self.ground.copy()
        else:
            img = cv.convertScaleAbs(self.ground, alpha=max(0.0, dim))
            if dim > 0:
                pre = min(1., dim*50)
                bias = np.array([1+7*(1-dim), 1.7+1.85*(1-dim), 1.2+.45*(1-dim)])*pre
                cv.add(img, tuple(map(float, np.maximum(0, bias - dim))), dst=img)
        if i >= 526:
            if i < 554:
                floor = img.copy()
                self.pool(floor, dim)
                t = (i-526)/28
                cv.addWeighted(img, 1-t, floor, t, 0, dst=img)
            else:
                self.pool(img, dim)
        for i, a in enumerate(poses):
            if not a[0]:
                continue
            y = 582 if i == 0 and a[1] > 580 else FLOOR[i]
            z = max(0, y-a[2])
            self.haze(img, v(a[1]+24, y-4), 146+z/4, 11+z*.12, (30, 15, 9), max(0, .28-z*.00091)*dim)
            if z < 10:
                self.haze(img, v(a[1], y-2), METAL[i][1]*1.72, 6, (10, 9, 8), 0.48*dim)
            x = a[6] + sin(a[8])*cos(a[9])*min(256, (y-a[7])/max(.42, sin(a[9])))
            self.haze(img, v(x, y-5), 212, 14, (255, 249, 202),
                      min(.15 if i else .74, max(0, .10+sin(a[9])))*hot)
            if not i and 254 < frame_number < 314:
                level = min(1., max(0, 2.5*sin(a[9])), (frame_number-254)/7, (314-frame_number)/6)
                hit = 615*.42 + x*.58
                self.haze(img, v(hit, 573), 230, 12, (255, 235, 127), level)
                self.haze(img, v(hit, 573), 154, 8, WHITE, level)
        for index in (2, 6, 5, -1, 1, 3, 4, 0):
            if index == -1:
                self.text(img, top, dim)
            elif poses[index, 0]:
                self.lamp(img, poses[index], index, (0.125+dim*0.875)*hot, hot)
        if entry < 1:
            img = cv.convertScaleAbs(img, alpha=entry)
        return img

    def frame(self, i):
        samples = self.clock[i]
        if self.previous is not None and np.array_equal(self.previous, samples):
            return self.cached
        # Only integrate distinct poses. Stationary holds have no shutter cost.
        result = self.paint(samples[0], i)
        if not np.array_equal(samples[0], samples[-1]):
            other = self.paint(samples[1], i)
            cv.addWeighted(result, .5, other, .5, 0, result)
            other = self.paint(samples[2], i)
            cv.addWeighted(other, .5, self.paint(samples[3], i), .5, 0, other)
            cv.addWeighted(result, .5, other, .5, 0, result)
        self.previous, self.cached = samples, result
        return result
