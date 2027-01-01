/* reel: the arcade's screens that nobody plays, as a list of what the console copies in each vertical blank.

   layers ASSETS SCRIPT FIRST LAST | reel SCENES BASE OUT.bin OUT.inc [PREVIEW_DIR]
   SCENES has a line a scene: reel first last window text_dx flags (window: the arcade's x of the screen's left side; flags: 1
   the sprites are in the text's layer, 2 its long lines of text are set closer, 4 a picture stays 4 frames
   at least, 8 what is in front scrolls with A,
   16 without the arcade's credits, 32 what moves in front, sprites alone, is carried by its layer's scroll, 64 Marge's:
   'bring_in'). BASE: where OUT.bin is for the console.

   The console's first layer is what is in front (the arcade's B and the sprites before it), the second what is behind (A and
   the sprites behind B), each scrolling as the arcade's does; the third, of 4 colours, the text. A picture's new tiles go to
   places of the video RAM that the one on the screen does not use, over as many blanks as they need, and its map with the last:
   where the arcade changes more than the console can copy, a picture stays for some frames. A scene begins with the screen
   off. A palette's colours are the arcade's pens, so that its fades are the console's too.

   A record (main.s's play_reel), a vertical blank: byte the frames it stays, byte flags (80 the screen is off, 10 nothing but its
   frames, 20 the end, 08 the second layer's lines are torn apart: reel.s's table), word a sound, words the scrolls of the first layer and of the second (x, y), the palette's place
   in the ring (0: the same), the next record's, word its copies; each copy: words video RAM, place, bank and 2115 (80, or 81:
   down a column), bytes. The records are packed (packer). */
#include "layers.h"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <random>
#include <set>
#include <string>
#include <vector>
using std::vector;

constexpr int W = 256, H = 224, NONE = 0xFFFF;
constexpr int BUDGET = 43000, RUN_COST = 1100;      /* a blank's clocks, a copy's */
struct plane_info { int slots, first_slot, words, tile_base, map, map_columns; };
/* the video RAM, in words: the layers' tiles and maps (main.s has the same) */
constexpr plane_info PLANES[3] = { { 512, 0, 16, 0x0000, 0x6000, 64 }, { 1024, 0, 16, 0x2000, 0x6800, 64 }, { 384, 128, 8, 0x7000, 0x7000, 32 } };

struct scene { std::string reel; int first, last, window, text_dx, flags; };
struct picture { frame_head head; vector<uint16_t> pixels[3], far; int x[3], y[3]; };      /* far: A's, half a map away, when its lines are torn apart */
using tile = std::array<uint8_t, 64>;       /* pens of the tile's palette, 0 seen through */
struct run { int video; uint32_t from; int bytes, down = 0; };

static vector<uint8_t> g_out; static uint32_t g_base; static std::string g_preview;
static vector<vector<uint8_t>> g_pieces;     /* what the records copy: a run's 'from' is its number here, from 1 */
static uint32_t place(const vector<uint8_t> &data) { g_pieces.push_back(data); return (uint32_t)g_pieces.size(); }
static void word(vector<uint8_t> &to, int value) { to.push_back((uint8_t)value); to.push_back((uint8_t)(value >> 8)); }

/* A reel as the SA-1 unpacks it, ahead of the picture, into a ring in the cartridge's RAM: a packet a record, the record and
   then its data. Everything has its place in the ring here already. A packet: a word, how much of the ring it takes, 0 the
   reel's end; then a byte n at a time: 00-7E the n + 1 bytes that follow; 80-FF (n & 7F) + 3 bytes from a place in the ring, a
   word; 7F and 0 the packet's end, 1 on in the cartridge's next bank, 2 on at the ring's beginning */
constexpr int RING = 0xC000, RING_AT = 0x4000;       /* (main.s has the same) */
struct packer
{
	struct packet { long from, to, need; };         /* of 'bytes'; how much of the ring */
	vector<uint8_t> bytes; vector<long> at;         /* a byte's place, counted on without the ring's turns */
	vector<packet> packets; long now = 0;
	int room(int size) { if (now % RING + size > RING) now += RING - now % RING; return (int)(RING_AT + now % RING); }
	void put(const vector<uint8_t> &data) { for (uint8_t b : data) { bytes.push_back(b); at.push_back(now++); } }
	uint32_t write()
	{
		constexpr int LEAST = 3, MOST = 130, TRIES = 800; const long n = (long)bytes.size();
		vector<int> longest(n), source(n); std::vector<long> head(1 << 16, -1), before(n, -1);
		vector<bool> begins(n + 1); for (auto &p : packets) begins[p.from] = true;
		/* how far a token from i can go: to its packet's end or the ring's */
		vector<int> free(n + 1, 0); for (long i = n; i--;) free[i] = i + 1 == n || begins[i + 1] || at[i + 1] != at[i] + 1 || at[i + 1] % RING == 0 ? 1 : std::min(free[i + 1] + 1, 1 << 20);
		vector<int> whole(n + 1, 0); for (long i = n; i--;) whole[i] = i + 1 == n || at[i + 1] != at[i] + 1 || at[i + 1] % RING == 0 ? 1 : std::min(whole[i + 1] + 1, 1 << 20);
		for (long i = 0; i + 2 < n; i++)
		{
			const unsigned h = (bytes[i] | bytes[i + 1] << 8 | (unsigned)bytes[i + 2] << 16) * 2654435761u >> 16; int tries = 0;
			for (long j = head[h]; j >= 0 && at[i] + MOST - at[j] < RING && tries < TRIES && longest[i] < MOST; j = before[j], tries++)
			{
				const int most = std::min({ MOST, free[i], whole[j] }); int l = 0; while (l < most && bytes[j + l] == bytes[i + l]) l++;
				if (l > longest[i]) { longest[i] = l; source[i] = (int)(RING_AT + at[j] % RING); }
			}
			before[i] = head[h]; head[h] = i;
		}
		vector<float> cost(n + 1, 0); vector<int> step(n), kind(n); constexpr float TOKEN = 0.7f;       /* (a token's time, in bytes) */
		for (long i = n; i--;)
		{
			float best = 1e18f; for (int l = 1; l <= std::min(127, free[i]); l++) if (const float c = 1 + l + TOKEN + cost[i + l] - cost[i + 1]; c < best) { best = c; step[i] = l; kind[i] = 0; }
			for (int l = LEAST; l <= longest[i]; l++) if (const float c = 3 + TOKEN + cost[i + l] - cost[i + 1]; c <= best) { best = c; step[i] = l; kind[i] = 1; }
			cost[i] = best + cost[i + 1]; if (cost[i] > 1e6f) { const float less = cost[i]; for (long k = i; k <= std::min(n, i + 200); k++) cost[k] -= less; }
		}
		const uint32_t begin = (uint32_t)g_out.size(); uint32_t first = begin;
		auto emit = [&](const vector<uint8_t> &t) { if ((g_out.size() & 0xFFFF) + t.size() + 2 > 0x10000) { g_out.push_back(0x7F); g_out.push_back(1); g_out.resize((g_out.size() + 0xFFFF) & ~(size_t)0xFFFF, 0xFF); } g_out.insert(g_out.end(), t.begin(), t.end()); };
		for (auto &p : packets)
		{
			emit({ 0x7F, 0, (uint8_t)p.need, (uint8_t)(p.need >> 8) }); if (&p == &packets[0]) first = (uint32_t)g_out.size() - 2;
			for (long i = p.from; i < p.to; i += step[i])
			{
				if (i && at[i] != at[i - 1] + 1) emit({ 0x7F, 2 }); else if (i && at[i] % RING == 0) emit({ 0x7F, 2 });
				if (kind[i]) emit({ (uint8_t)(0x80 | (step[i] - LEAST)), (uint8_t)source[i], (uint8_t)(source[i] >> 8) });
				else { vector<uint8_t> t = { (uint8_t)(step[i] - 1) }; t.insert(t.end(), bytes.begin() + i, bytes.begin() + i + step[i]); emit(t); }
			}
		}
		emit({ 0x7F, 0, 0, 0 });
		fprintf(stderr, "  packed: %zu KB to %zu\n", bytes.size() >> 10, (g_out.size() - begin) >> 10);
		return g_base + first;
	}
};

struct records
{
	vector<vector<uint8_t>> all;
	void add(int stay, int flags, int sound, const picture *p, uint32_t palette, const vector<run> &runs)
	{
		while (stay > 255) { /* (a record is a blank and those it stays) */ vector<uint8_t> r = { 255, 0 }; for (int i = 0; i < 8; i++) word(r, 0); r[1] = 0x10; all.push_back(r); stay -= 256; }
		vector<uint8_t> r = { (uint8_t)stay, (uint8_t)(flags | (p && p->head.lines ? 8 : 0)) }; word(r, sound);
		for (int i = 0; i < 2; i++) { word(r, p ? p->x[i] : 0); word(r, p ? p->y[i] - 1 : 0); }
		word(r, (int)palette); word(r, 0); word(r, (int)runs.size());
		for (const run &c : runs) { word(r, c.video); word(r, (int)c.from); word(r, c.down ? 0x8140 : 0x8040); word(r, c.bytes); }
		all.push_back(r);
	}
	uint32_t write()
	{
		packer pack; if (g_pieces.size() > 0xFFFF) { fprintf(stderr, "a reel of too many pieces\n"); exit(1); }
		for (size_t i = 0; i < all.size(); i++)
		{
			vector<uint8_t> &r = all[i]; const long from = (long)pack.bytes.size(), was = pack.now;
			auto get = [&](size_t k) { return r[k] | r[k + 1] << 8; }; auto set = [&](size_t k, int v) { r[k] = (uint8_t)v; r[k + 1] = (uint8_t)(v >> 8); };
			/* the places first, then what has them */
			struct part { int number; long at; }; vector<part> parts; const int size = (int)r.size(); pack.room(size); const long own = pack.now; pack.now += size;
			auto give = [&](size_t k) { const int number = get(k); if (!number) return; const int place = pack.room((int)g_pieces[number - 1].size()); parts.push_back({ number, pack.now }); pack.now += (long)g_pieces[number - 1].size(); set(k, place); };
			give(12); for (int c = 0; c < get(16); c++) give(18 + 8 * c + 2);
			if (i + 1 < all.size()) { set(14, pack.room((int)all[i + 1].size())); }        /* the next record */
			const long end = pack.now; pack.now = own; pack.put(r); for (auto &p : parts) { pack.now = p.at; pack.put(g_pieces[p.number - 1]); } pack.now = end;
			if (end - was >= RING) { fprintf(stderr, "a record of %ld bytes, past the ring\n", end - was); exit(1); }
			pack.packets.push_back({ from, (long)pack.bytes.size(), end - was });
		}
		g_pieces.clear(); return pack.write();
	}
};

static int distance(int a, int b) { int sum = 0; for (int s = 0; s < 15; s += 5) { const int d = (a >> s & 31) - (b >> s & 31); sum += d * d * (s == 5 ? 2 : 1); } return sum; }

/* the pens' colours to 'count' palettes of 'size': the pens whose colours are the same in every frame are one, then the
   nearest ones are, until the tiles' sets fit */
struct palettes
{
	vector<int> of;                 /* a pen's class */
	vector<vector<int>> held;       /* the palettes' classes */
	vector<int> pen;                /* a class's pen */
	vector<vector<int>> alike;
};
static palettes share(const vector<picture> &pictures, const vector<int> &planes, int count, int size, const char *name)
{
	palettes p; p.of.resize(4096); std::map<vector<int>, int> known; vector<vector<int>> track; vector<bool> used(4096);
	for (auto &q : pictures) for (int plane : planes) for (int pen : q.pixels[plane]) if (pen != NONE) used[pen & 4095] = true;
	for (auto &q : pictures) for (int pen : q.far) if (planes[0] != 2 && pen != NONE) used[pen & 4095] = true;
	for (int pen = 0; pen < 4096; pen++) if (used[pen])
	{
		vector<int> t; for (auto &q : pictures) t.push_back(q.head.palette[pen]);
		auto [at, fresh] = known.emplace(t, (int)track.size()); if (fresh) { track.push_back(t); p.pen.push_back(pen); } p.of[pen] = at->second;
	}
	vector<int> now(track.size()); for (size_t i = 0; i < now.size(); i++) now[i] = (int)i;
	std::map<std::set<int>, long> sets;
	for (auto &q : pictures) for (int plane : planes) for (int y = -(q.y[plane] & 7); y < H; y += 8) for (int x = -(q.x[plane] & 7); x < W; x += 8)
	{
		std::set<int> own; int last = -1;
		for (int j = std::max(y, 0); j < std::min(y + 8, H); j++) for (int i = std::max(x, 0); i < std::min(x + 8, W); i++)
			if (int pen = q.pixels[plane][j * W + i]; pen != NONE && pen != last) { last = pen; own.insert(p.of[pen & 4095]); }
		if (!own.empty()) sets[own]++;
	}
	for (auto &q : pictures) if (planes[0] != 2 && !q.far.empty()) for (int y = 0; y < H; y += 8) for (int x = 0; x < W; x += 8)
	{
		std::set<int> own; for (int j = y; j < y + 8; j++) for (int i = x; i < x + 8; i++) if (int pen = q.far[j * W + i]; pen != NONE) own.insert(p.of[pen & 4095]);
		if (!own.empty()) sets[own]++;
	}
	int joined = 0; const int limit = size == 3 ? 400 : 4000;
	for (;;)
	{
		std::set<std::set<int>> all; for (auto &[own, n] : sets) { std::set<int> s; for (int c : own) s.insert(now[c]); all.insert(s); }
		vector<std::set<int>> wide; for (auto &a : all) { bool inside = false; for (auto &b : all) if (a != b && std::includes(b.begin(), b.end(), a.begin(), a.end())) { inside = true; break; } if (!inside) wide.push_back(a); }
		bool fits = std::all_of(wide.begin(), wide.end(), [&](auto &s) { return (int)s.size() <= size; });
		for (int seed = 0; fits && seed < limit; seed++)
		{
			std::mt19937 chance(seed); vector<std::pair<double, int>> order; for (size_t i = 0; i < wide.size(); i++) order.push_back({ -(double)wide[i].size() + 3 * (chance() / 4294967296.0), (int)i }); std::sort(order.begin(), order.end());
			vector<std::set<int>> held(count); bool good = true;
			for (auto &[_, i] : order)
			{
				int best = -1, least = 1000; for (int k = 0; k < count; k++) { int more = 0; for (int c : wide[i]) more += !held[k].count(c); if ((int)held[k].size() + more <= size && more * 100 - (int)held[k].size() < least) { least = more * 100 - (int)held[k].size(); best = k; } }
				if (best < 0) { good = false; break; } held[best].insert(wide[i].begin(), wide[i].end());
			}
			if (!good) continue;
			for (auto &s : held) p.held.emplace_back(s.begin(), s.end());
			for (int &c : p.of) if (!now.empty()) c = now[c];
			if (joined) fprintf(stderr, "  %s: %d colours joined of %zu\n", name, joined, track.size());
			return p;
		}
		/* the two nearest that are left, among those of a set too wide if there is one */
		std::set<int> among; for (auto &s : wide) if ((int)s.size() > size) among.insert(s.begin(), s.end()); if (among.size() < 2) for (auto &s : wide) among.insert(s.begin(), s.end());
		long best = -1; int a = 0, b = 0;
		for (int i : among) for (int j : among) if (i < j) { long sum = 0; for (size_t f = 0; f < track[i].size(); f += 1 + track[i].size() / 16) sum += distance(track[i][f], track[j][f]); if (best < 0 || sum < best) { best = sum; a = i; b = j; } }
		if (best < 0) { fprintf(stderr, "%s: no palettes\n", name); exit(1); }
		for (int &c : now) if (c == b) c = a;
		joined++;
	}
}

/* Marge's screen is as wide as the arcade's: her bubble, at its left, goes a little to the right, over her hair, and the two names to the left */
static void bring_in(uint16_t *a, const uint16_t *palette)
{
	constexpr int SEED_X = 74, SEED_Y = 8, HAIR_X = 50, HAIR_Y = 44, RIGHT = 16, UP = 2, LEFT = 11, NAMES_X = 183, NAMES_Y = 119;
	static uint16_t was[320 * 224]; memcpy(was, a, sizeof(was));
	/* the bubble: the white there, what is inside it, and its outline */
	const uint16_t white = was[SEED_Y * 320 + SEED_X]; const int colour = white == NONE ? 0 : palette[white & 4095];
	if ((colour & 31) * 3 > (colour >> 10 & 31) * 2 && (colour >> 5 & 31) * 3 > (colour >> 10 & 31) * 2)
	{
		constexpr int BW = 100, BH = 48; static uint8_t in[BH][BW]; memset(in, 0, sizeof(in)); vector<std::pair<int, int>> next = { { SEED_X, SEED_Y } };
		auto flood = [&](int mark, auto may) { while (!next.empty()) { auto [x, y] = next.back(); next.pop_back(); if (x < 0 || y < 0 || x >= BW || y >= BH || in[y][x] || !may(x, y)) continue; in[y][x] = (uint8_t)mark; next.insert(next.end(), { { x + 1, y }, { x - 1, y }, { x, y + 1 }, { x, y - 1 } }); } };
		flood(1, [&](int x, int y) { return was[y * 320 + x] == white; });
		next = { { 0, BH - 1 } }; flood(2, [&](int, int) { return true; });
		auto own = [&](int x, int y) { return x >= 0 && y >= 0 && x < BW && y < BH && in[y][x] != 2; };
		auto near = [&](int x, int y) { for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) if (own(x + i, y + j)) return true; return false; };
		const uint16_t hair = was[HAIR_Y * 320 + HAIR_X];
		for (int y = 0; y < BH; y++) for (int x = 0; x < BW; x++) if (near(x, y)) a[y * 320 + x] = hair;
		for (int y = 0; y < BH; y++) for (int x = 0; x < BW; x++) if (near(x, y) && y >= UP) a[(y - UP) * 320 + x + RIGHT] = was[y * 320 + x];
	}
	const uint16_t ground = was[2 * 320 + 296];
	for (int y = 0; y < NAMES_Y; y++) for (int x = NAMES_X; x < 304; x++) if (was[y * 320 + x] != ground) a[y * 320 + x] = ground;
	for (int y = 0; y < NAMES_Y; y++) for (int x = NAMES_X; x < 304; x++) if (was[y * 320 + x] != ground) a[y * 320 + x - LEFT] = was[y * 320 + x];
}

static picture take(const frame_head &head, uint16_t (*in)[320 * 224], const uint8_t *behind, const scene &s, int (&held)[2])
{
	if (s.flags & 64) bring_in(in[1], head.palette);
	picture p; p.head = head; for (auto &v : p.pixels) v.assign(W * H, NONE);
	bool front = false; for (int y = 0; y < H && !front; y++) for (int x = 0; x < W; x++) if (in[2][y * 320 + s.window + x] != NONE) { front = true; break; }
	for (int i = 0; i < 2; i++)
	{
		const int map = i ? 1 : 2; const bool still = (i == 0 && !front) || (head.uneven >> map & 9);
		if (i == 0 && s.flags & 8) { p.x[0] = (head.x[1] + s.window) & 511; p.y[0] = head.y[1] & 255; continue; }
		p.x[i] = still ? 0 : (head.x[map] + s.window) & 511; p.y[i] = still ? 0 : head.y[map] & 255;
	}
	(void)held; p.x[2] = p.y[2] = 0;
	for (int y = 0; y < H; y++) for (int x = 0; x < W; x++)
	{
		const int from = y * 320 + s.window + x, to = y * W + x, sprite = in[3][from], hidden = behind[from];
		int a = in[1][from], b = in[2][from];
		if (sprite != NONE)
		{
			if (s.flags & 1 && !(hidden & 2)) p.pixels[2][to] = sprite;
			else if (hidden & 1) { if (a == NONE) a = sprite; }
			else if (hidden & 2) a = sprite;
			else b = sprite;
		}
		p.pixels[0][to] = b; p.pixels[1][to] = a;
	}
	if (head.lines) { p.far.resize(W * H); for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) p.far[y * W + x] = in[4][y * 320 + s.window + x]; }
	if (s.flags & 32 && !front)
	{
		/* only sprites in front: the layer's scroll carries them, so that one that moves is the same tiles */
		int left = W, top = H; for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) if (p.pixels[0][y * W + x] != NONE) { left = std::min(left, x); top = std::min(top, y); }
		if (top < H) { p.x[0] = -left & 511; p.y[0] = -top & 255; }
	}
	/* the text: a row of tiles at a time, moved, and set closer if it is too long */
	for (int row = 0; row < H / 8; row++)
	{
		/* its pieces, 3 empty tiles or more between them */
		vector<std::pair<int, int>> pieces;
		for (int c = 2; c < 38; c++)
		{
			bool any = false; for (int y = 8 * row; y < 8 * row + 8; y++) for (int x = 8 * c; x < 8 * c + 8; x++) any |= in[0][y * 320 + x] != NONE;
			if (!any) continue;
			if (!pieces.empty() && 8 * c - pieces.back().second < 25) pieces.back().second = 8 * c + 7; else pieces.push_back({ 8 * c, 8 * c + 7 });
		}
		for (auto &[left, right] : pieces)
		{
		const int cells = (right - left) / 8 + 1; const bool close = s.flags & 2 && cells > 32;
		int dx = s.text_dx - s.window; if (s.flags & 2) { if (close) dx = (W - 7 * cells) / 2 - left; else dx = std::clamp(-s.window, 4 - left, W - 4 - (right + 1)); }
		for (int y = 8 * row; y < 8 * row + 8; y++) for (int x = left; x <= right; x++)
		{
			if (in[0][y * 320 + x] == NONE || (s.flags & 16 && y >= 208 && x < 128)) continue;       /* (without the arcade's credits) */
			int to = x + dx; if (close) { if ((x & 7) == 7) continue; to -= (x - left) / 8; }
			if (to >= 0 && to < W) p.pixels[2][y * W + to] = in[0][y * 320 + x];
		}
		}
	}
	return p;
}

struct video
{
	struct pool { vector<int> kept; vector<long> last; std::map<vector<uint8_t>, int> where; vector<vector<uint8_t>> has; vector<int> map; } p[3];
	long clock = 0;
	video() { for (int i = 0; i < 3; i++) { p[i].last.assign(PLANES[i].slots, -1); p[i].has.resize(PLANES[i].slots); p[i].kept.assign(PLANES[i].slots, 0); p[i].map.assign(PLANES[i].map_columns * 32, -1); } }
};

/* what a picture needs that the video RAM has not; false if its tiles do not fit */
struct plan { vector<run> tiles, maps; vector<vector<uint8_t>> data, map_data; long cost = 0; };
static vector<uint8_t> planar(const tile &t, int planes)
{
	vector<uint8_t> out(8 * planes); for (int y = 0; y < 8; y++) for (int x = 0; x < 8; x++) for (int b = 0; b < planes; b++) if (t[8 * y + x] >> b & 1) out[(b >> 1) * 16 + 2 * y + (b & 1)] |= 0x80 >> x; return out;
}
static bool prepare(video &v, const picture &q, const palettes *pal, plan &out, bool whole)
{
	out = plan(); v.clock++;
	for (int i = 0; i < 3; i++)
	{
		const plane_info &info = PLANES[i]; video::pool &pool = v.p[i]; const palettes &own = pal[i == 2]; const int planes = i == 2 ? 2 : 4;
		struct cell { int at, palette; vector<uint8_t> data; }; vector<cell> cells;
		const int sx = q.x[i], sy = q.y[i];
		const bool torn = i == 1 && !q.far.empty();
		for (int half = 0; half <= torn; half++) for (int r = 0; r <= H / 8; r++) for (int c = 0; c <= W / 8; c++)
		{
			const vector<uint16_t> &from = half ? q.far : q.pixels[i];
			const int x0 = 8 * c - (sx & 7), y0 = 8 * r - (sy & 7); if (x0 >= W || y0 >= H) continue;
			if (torn && (sx & 7 || sy & 7)) { fprintf(stderr, "torn lines that are not at a tile\n"); exit(1); }
			tile t{}; std::set<int> used;
			for (int y = 0; y < 8; y++) for (int x = 0; x < 8; x++) { const int px = x0 + x, py = y0 + y; if (px < 0 || py < 0 || px >= W || py >= H) continue; const int pen = from[py * W + px]; if (pen != NONE) used.insert(own.of[pen & 4095]); }
			int which = 0; if (!used.empty()) for (which = 0; which < (int)own.held.size(); which++) if (std::includes(own.held[which].begin(), own.held[which].end(), used.begin(), used.end())) break;
			for (int y = 0; y < 8; y++) for (int x = 0; x < 8; x++) { const int px = x0 + x, py = y0 + y; if (px < 0 || py < 0 || px >= W || py >= H) continue; const int pen = from[py * W + px]; if (pen != NONE) t[8 * y + x] = (uint8_t)(1 + (std::find(own.held[which].begin(), own.held[which].end(), own.of[pen & 4095]) - own.held[which].begin())); }
			const int column = ((sx >> 3) + c + 32 * half) & (info.map_columns - 1), line = ((sy >> 3) + r) & 31;
			cells.push_back({ (column >> 5) * 1024 + line * 32 + (column & 31), which, planar(t, planes) });
		}
		/* those it has stay; the new ones take the places longest without use, together where they can */
		vector<vector<uint8_t>> fresh; std::set<vector<uint8_t>> seen;
		for (auto &c : cells) if (seen.insert(c.data).second) { if (auto f = pool.where.find(c.data); f != pool.where.end()) pool.last[f->second] = v.clock; else fresh.push_back(c.data); }
		vector<int> free; for (int s = 0; s < info.slots; s++) if (pool.last[s] < (whole ? v.clock : pool.kept[s] ? 1L << 60 : v.clock) && pool.last[s] != v.clock && (whole || !pool.kept[s])) free.push_back(s);
		if (free.size() < fresh.size()) { if (whole) fprintf(stderr, "  layer %d: %zu tiles, %zu places\n", i, fresh.size(), free.size()); return false; }
		if (!fresh.empty())
		{
			/* the longest stretches of free places first */
			vector<std::pair<int, int>> stretches; for (int s : free) if (!stretches.empty() && stretches.back().first + stretches.back().second == s) stretches.back().second++; else stretches.push_back({ s, 1 });
			std::stable_sort(stretches.begin(), stretches.end(), [](auto &a, auto &b) { return a.second > b.second; });
			/* the shortest that takes them all, if there is one */
			size_t first = 0; while (first + 1 < stretches.size() && stretches[first + 1].second >= (int)fresh.size()) first++; std::swap(stretches[0], stretches[first]);
			size_t at = 0;
			for (size_t k = 0; k < stretches.size() && at < fresh.size(); k++)
			{
				const auto [slot, length] = stretches[k];
				vector<uint8_t> data; const int from = slot; int n = 0;
				for (; n < length && at < fresh.size() && data.size() < 0x1000; n++, at++)
				{
					const int s = from + n; if (!pool.has[s].empty()) pool.where.erase(pool.has[s]);
					pool.has[s] = fresh[at]; pool.where[fresh[at]] = s; pool.last[s] = v.clock; data.insert(data.end(), fresh[at].begin(), fresh[at].end());
				}
				out.tiles.push_back({ info.tile_base + info.words * (info.first_slot + from), 0, (int)data.size() }); out.data.push_back(data);
				if (n < length) stretches.push_back({ from + n, length - n });       /* (a copy of 4 KB at most) */
			}
		}
		/* the map's words that change, near ones together */
		std::map<int, int> changed;
		for (auto &c : cells)
		{
			const int value = (info.first_slot + pool.where[c.data]) | (i == 2 ? c.palette << 10 | 0x2000 : (c.palette + 2) << 10);
			if (pool.map[c.at] != value) { pool.map[c.at] = value; changed[c.at] = value; }
		}
		/* by rows, or down the columns (the video RAM's address 32 on after each word): what costs less */
		vector<run> ways[2]; vector<vector<uint8_t>> way_data[2]; long costs[2] = { 0, 0 };
		for (int down = 0; down < 2; down++)
		{
			vector<int> order; for (auto &[at, _] : changed) order.push_back(at);
			auto key = [&](int at) { return down ? at / 1024 * 1024 + (at & 31) * 32 + (at >> 5 & 31) : at; };
			std::sort(order.begin(), order.end(), [&](int x, int y) { return key(x) < key(y); });
			const int step = down ? 32 : 1; int from = -1, to = -1;
			auto close = [&] { if (from < 0) return; vector<uint8_t> data; for (int k = from; k <= to; k += step) word(data, pool.map[k] < 0 ? 0 : pool.map[k]); ways[down].push_back({ info.map + from, 0, (int)data.size(), down }); costs[down] += RUN_COST + 8 * (long)data.size(); way_data[down].push_back(data); };
			for (int at : order)
			{
				const bool near = from >= 0 && at / 1024 == from / 1024 && (down ? (at & 31) == (from & 31) : at - to < 60);
				if (near) to = at; else { close(); from = to = at; }
			}
			close();
		}
		const int way = costs[1] < costs[0]; out.maps.insert(out.maps.end(), ways[way].begin(), ways[way].end()); out.map_data.insert(out.map_data.end(), way_data[way].begin(), way_data[way].end());
	}
	for (auto &r : out.tiles) out.cost += RUN_COST + 8 * r.bytes; for (auto &r : out.maps) out.cost += RUN_COST + 8 * r.bytes;
	return true;
}
static void shown(video &v) { for (int i = 0; i < 3; i++) for (size_t s = 0; s < v.p[i].last.size(); s++) v.p[i].kept[s] = v.p[i].last[s] == v.clock; }

static void look(const video &v, const picture &q, const palettes *pal, const vector<int> &colours, const std::string &path)
{
	vector<uint8_t> out(W * H * 3);
	for (int y = 0; y < H; y++) for (int x = 0; x < W; x++)
	{
		int colour = colours[0];
		for (int i : { 1, 0, 2 })
		{
			const int mx = (x + q.x[i]) & (8 * PLANES[i].map_columns - 1), my = (y + q.y[i]) & 255, w = v.p[i].map[(mx >> 8) * 1024 + (my >> 3) * 32 + ((mx >> 3) & 31)]; if (w < 0) continue;
			const auto &d = v.p[i].has[(w & 1023) - PLANES[i].first_slot]; int pen = 0; if (d.empty()) continue;
			for (int b = 0; b < (i == 2 ? 2 : 4); b++) pen |= (d[(b >> 1) * 16 + 2 * (my & 7) + (b & 1)] >> (7 - (mx & 7)) & 1) << b;
			if (pen) colour = colours[(w >> 10 & 7) * (i == 2 ? 4 : 16) + pen];
		}
		for (int k = 0; k < 3; k++) out[3 * (y * W + x) + k] = (uint8_t)((colour >> (5 * k) & 31) * 255 / 31);
	}
	FILE *f = fopen(path.c_str(), "wb"); fprintf(f, "P6 %d %d 255\n", W, H); fwrite(out.data(), 1, out.size(), f); fclose(f);
}

static vector<int> colours_at(const picture &q, const palettes *pal)
{
	vector<int> c(128); c[0] = q.head.palette[q.head.background];
	for (int k = 0; k < 8; k++) { if (k) c[4 * k] = 0; for (size_t i = 0; i < pal[1].held[k].size(); i++) c[4 * k + 1 + i] = q.head.palette[pal[1].pen[pal[1].held[k][i]]]; }
	for (int k = 0; k < 6; k++) for (size_t i = 0; i < pal[0].held[k].size(); i++) c[16 * (k + 2) + 1 + i] = q.head.palette[pal[0].pen[pal[0].held[k][i]]];
	return c;
}

static void encode(records &rec, const scene &s, vector<picture> &pictures)
{
	const std::string name = s.reel + " " + std::to_string(s.first);
	const palettes pal[2] = { share(pictures, { 0, 1 }, 6, 15, (name + " layers").c_str()), share(pictures, { 2 }, 8, 3, (name + " text").c_str()) };
	video v; plan p; vector<int> colours; const int n = (int)pictures.size(); int changes = 0, slowest = 0, cuts = 0; vector<int> sounds;
	auto sound_until = [&](int from, int to) { for (int k = from; k <= to && k < n; k++) for (int i = 0; i < pictures[k].head.sound_count; i++) sounds.push_back(pictures[k].head.sounds[i]); };
	auto next_sound = [&] { if (sounds.empty()) return 0; const int r = sounds.front(); sounds.erase(sounds.begin()); return r; };
	auto put = [&](plan &q) { for (size_t i = 0; i < q.tiles.size(); i++) q.tiles[i].from = place(q.data[i]); for (size_t i = 0; i < q.maps.size(); i++) q.maps[i].from = place(q.map_data[i]); };
	auto palette = [&](const picture &q) -> uint32_t { auto c = colours_at(q, pal); if (c == colours) return 0; colours = c; vector<uint8_t> d; for (int k : c) word(d, k); return place(d); };
	if (!prepare(v, pictures[0], pal, p, true)) { fprintf(stderr, "%s: too many tiles\n", name.c_str()); exit(1); }
	/* the maps' other words are empty: every map from nothing (the player clears them when a scene begins) */
	put(p); vector<run> all = p.tiles; all.insert(all.end(), p.maps.begin(), p.maps.end());
	sound_until(0, 0); rec.add(0, 0x80, next_sound(), &pictures[0], palette(pictures[0]), all); shown(v);
	int at = 0;         /* the picture on the screen, from this frame on */
	while (at + 1 < n)
	{
		/* the next that is not the same */
		int next = at + 1; auto same = [&](int k) { const picture &a = pictures[at], &b = pictures[k]; for (int i = 0; i < 3; i++) if (a.x[i] != b.x[i] || a.y[i] != b.y[i] || a.pixels[i] != b.pixels[i]) return false; if (a.far != b.far) return false; return colours_at(b, pal) == colours && !b.head.sound_count; };
		while (next < n && same(next)) next++;
		if (s.flags & 4 && next < n) next = std::min(n - 1, std::max(next, at + 4));
		if (next == n) { rec.add(n - at - 2 < 0 ? 0 : n - at - 2, 0, next_sound(), &pictures[at], 0, {}); break; }
		if (next - at > 1) rec.add(next - at - 2, 0, next_sound(), &pictures[at], 0, {});
		/* its copies, or a later one's, as the blanks until then allow */
		for (int blanks = 1;; blanks++)
		{
			const int to = std::min(next + blanks - 1, n - 1); video tried = v; plan q;
			const bool room_for_all = prepare(tried, pictures[to], pal, q, false);
			/* the copies shared among the blanks: the maps in the last */
			vector<std::pair<run, vector<uint8_t>>> left; for (size_t i = 0; i < q.tiles.size(); i++) left.push_back({ q.tiles[i], q.data[i] });
			long maps = 1500; for (auto &r : q.maps) maps += RUN_COST + 8 * r.bytes; vector<vector<std::pair<run, vector<uint8_t>>>> given(blanks); vector<long> cost(blanks, 0); cost[blanks - 1] = maps;
			if (!room_for_all || (maps > BUDGET && blanks == 4))
			{
				/* another picture altogether: with the screen off, as a scene's first */
				v = video(); plan w; if (!prepare(v, pictures[next], pal, w, true)) { fprintf(stderr, "%s: frame %d: too many tiles\n", name.c_str(), s.first + next); exit(1); }
				put(w); vector<run> runs = w.tiles; runs.insert(runs.end(), w.maps.begin(), w.maps.end()); sound_until(at + 1, next);
				rec.add(0, 0x80, next_sound(), &pictures[next], palette(pictures[next]), runs); shown(v); at = next; changes++; cuts++; break;
			}
			bool good = maps <= BUDGET; int b = 0;
			while (good && !left.empty())
			{
				if (b == blanks) { good = false; break; }
				auto &[r, data] = left.front(); const long room = BUDGET - cost[b] - RUN_COST; const int unit = 64, bytes = (int)std::min<long>(room / 8 / unit * unit, r.bytes);
				if (bytes <= 0) { b++; continue; }
				given[b].push_back({ { r.video, 0, bytes }, vector<uint8_t>(data.begin(), data.begin() + bytes) }); cost[b] += RUN_COST + 8 * bytes;
				if (bytes == r.bytes) left.erase(left.begin()); else { r.video += bytes / 2; r.bytes -= bytes; data.erase(data.begin(), data.begin() + bytes); }
			}
			if (!good) { if (blanks > 40) { fprintf(stderr, "%s: a picture of more than 40 blanks\n", name.c_str()); exit(1); } continue; }
			v = tried; sound_until(at + 1, to); changes++; slowest = std::max(slowest, blanks);
			for (int k = 0; k < blanks; k++)
			{
				vector<run> runs; for (auto &[r, data] : given[k]) { r.from = place(data); runs.push_back(r); }
				const bool last = k == blanks - 1; if (last) { put(q); runs.insert(runs.end(), q.maps.begin(), q.maps.end()); }
				rec.add(0, 0, next_sound(), last ? &pictures[to] : &pictures[at], last ? palette(pictures[to]) : 0, runs);
			}
			shown(v); at = to;
			if (!g_preview.empty() && (changes % 12 == 1)) { char b2[64]; snprintf(b2, sizeof(b2), "/%05d.ppm", s.first + to); look(v, pictures[to], pal, colours, g_preview + b2); }
			break;
		}
	}
	fprintf(stderr, "%s-%d: %d pictures in %d frames, %d blanks at most, %d cuts, %zu pieces so far\n", name.c_str(), s.last, changes, n, slowest, cuts, g_pieces.size());
}

int main(int argc, char **argv)
{
	if (argc < 5) return 1;
	vector<scene> scenes; FILE *f = fopen(argv[1], "r"); char line[512];
	while (f && fgets(line, sizeof(line), f)) { char reel[64]; scene s; if (line[0] != '#' && sscanf(line, "%63s %d %d %d %d %d", reel, &s.first, &s.last, &s.window, &s.text_dx, &s.flags) == 6) { s.reel = reel; scenes.push_back(s); } }
	g_base = (uint32_t)strtoul(argv[2], NULL, 16); 
	/* the data begins where the cartridge has room, in the middle of a bank */
	const size_t skipped = g_base & 0xFFFF; g_base -= (uint32_t)skipped; g_out.resize(skipped, 0xFF); if (argc > 5) g_preview = argv[5];
	static uint16_t in[5][320 * 224]; static uint8_t behind[320 * 224]; frame_head head; size_t at = 0; vector<picture> pictures; std::map<std::string, records> reels; vector<std::string> names; int held[2] = { 0, 0 };
	vector<int> between; std::map<std::string, uint32_t> begins;
	while (at < scenes.size() && fread(&head, sizeof(head), 1, stdin) == 1 && fread(in, sizeof(in[0]), 4, stdin) == 4 && fread(behind, sizeof(behind), 1, stdin) == 1 && (!head.lines || fread(in[4], sizeof(in[4]), 1, stdin) == 1))
	{
		const scene &s = scenes[at]; if ((int)head.number < s.first)
		{
			/* what sounds between two scenes comes with the second */
			if (at && scenes[at - 1].reel == s.reel && (int)head.number > scenes[at - 1].last) for (int i = 0; i < head.sound_count; i++) between.push_back(head.sounds[i]);
			continue;
		}
		for (int k : between) if (head.sound_count < 8) { for (int i = head.sound_count++; i > 0; i--) head.sounds[i] = head.sounds[i - 1]; head.sounds[0] = k; }
		between.clear();
		pictures.push_back(take(head, in, behind, s, held));
		if ((int)head.number < s.last) continue;
		if (!reels.count(s.reel)) names.push_back(s.reel);
		encode(reels[s.reel], s, pictures); pictures.clear(); at++;
		/* a reel's data and its records are together, after those before it */
		if (at == scenes.size() || scenes[at].reel != s.reel) { records &done = reels[s.reel]; done.add(0, 0x20, 0, nullptr, 0, {}); begins[s.reel] = done.write(); }
	}
	if (at < scenes.size()) { fprintf(stderr, "the frames end before the scenes\n"); return 1; }
	FILE *inc = fopen(argv[4], "w");
	for (auto &name : names) fprintf(inc, "reel_%s = $%06X\n", name.c_str(), begins[name]);
	fprintf(inc, "REELS_AT = $%06X\n", g_base + (uint32_t)skipped);
	fclose(inc); f = fopen(argv[3], "wb"); fwrite(g_out.data() + skipped, 1, g_out.size() - skipped, f); fclose(f); fprintf(stderr, "reels: %zu KB\n", g_out.size() >> 10); return 0;
}
