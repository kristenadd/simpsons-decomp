/* pack: what a stage has besides its code and its sprites, packed for unpack.s: the SA-1 brings it to the cartridge's RAM

   pack FILE... : each FILE (64 KB at most) to FILE.pack. When there is a FILE.base, that is what the RAM has already when FILE is unpacked
   over it, at the same place: a copy can be of what is not written over yet, too, as far back as the bank goes round
   A packet is a token, its literals, then a copy of what is there already:
     bits 4-5  the literals: 0 to 2, 3: a byte more tells (3 and it; FF: a word follows, their number)
     bits 6-7  how far back: 0 as far as the last time, 1 a byte says it, 2 a word
     bits 0-3  how many, less 2; 15: a byte more tells (17 and it; FF: a word follows, their number, 0 the end)
   The order in the file: the token, the literals' number, the literals, the distance, the copy's number. */
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
using namespace std;
typedef vector<uint8_t> Bytes;

struct State { int cost, rep, from, length, run; };     /* by a copy: where it began; 'run' literals before that */

static int more_literals(int count) { return count < 3 ? 0 : count < 258 ? 1 : 3; }
static int more_copied(int count) { return count < 17 ? 0 : count < 272 ? 1 : 3; }

/* what a copy to 'at' from 'back' before it can be of: the new, or, a bank round, the base. -1: neither */
constexpr int ROUND = 0x10000;
struct Source { const uint8_t *from; int room; };
static Source source(const Bytes &data, const Bytes &base, int at, int back)
{
	if (back <= at) return { data.data() + at - back, ROUND };
	const int place = at - back + ROUND;
	if (place < at || place >= (int)base.size()) return { nullptr, 0 };
	return { base.data() + place, (int)base.size() - place };
}

static Bytes pack(const Bytes &data, const Bytes &base)
{
	const int size = (int)data.size(), never = 1 << 30, depth = 500;
	vector<State> copied(size + 1, State{ never, 0, 0, 0, 0 }), plain = copied;   /* the cheapest way to a place: a copy ends there, or a literal */
	copied[0] = State{ 0, 0, 0, 0, 0 };
	vector<int> last(1 << 16, -1), before(size, -1);
	vector<int> base_last(1 << 16, -1), base_before(base.size(), -1);
	for (int at = 0; at + 1 < (int)base.size(); at++) { const int key = base[at] | base[at + 1] << 8; base_before[at] = base_last[key]; base_last[key] = at; }
	for (int at = 0; at < size; at++)
	{
		/* one literal more */
		const int longer = plain[at].cost < never ? plain[at].cost + 1 + more_literals(plain[at].run + 1) - more_literals(plain[at].run) : never;
		const int first = copied[at].cost < never ? copied[at].cost + 1 : never;
		if (longer < first) plain[at + 1] = State{ longer, plain[at].rep, 0, 0, plain[at].run + 1 };
		else plain[at + 1] = State{ first, copied[at].rep, 0, 0, 1 };
		/* or a copy, from the cheaper of the two (and from the other, whose last distance can be the better one) */
		static vector<pair<int, int>> matches; matches.clear();
		if (at + 1 < size)
		{
			const int key = data[at] | data[at + 1] << 8;
			int longest = 1, tries = depth;
			for (int other = last[key]; other >= 0 && tries--; other = before[other])
			{
				if (at + longest < size && data[other + longest] != data[at + longest]) continue;
				int length = 2;
				while (at + length < size && data[other + length] == data[at + length]) length++;
				if (length > longest) { matches.push_back({ length, at - other }); longest = length; if (length > 4000) break; }
			}
			before[at] = last[key]; last[key] = at;
			/* (the same place's first: it is the likeliest to go on) */
			auto of_base = [&](int other)
			{
				const int room = min(size - at, (int)base.size() - other);
				int length = 0;
				while (length < room && base[other + length] == data[at + length]) length++;
				if (length > longest) { matches.push_back({ length, at - other + ROUND }); longest = length; }
			};
			if (at < (int)base.size()) of_base(at);
			tries = depth;
			for (int other = base_last[key]; other >= at && tries-- && longest < 4000; other = base_before[other]) of_base(other);
		}
		for (int which = 0; which < 2; which++)
		{
			const State &here = which ? plain[at] : copied[at];
			if (here.cost >= never) continue;
			const int run = which ? here.run : 0;
			auto reach = [&](int length, int back, int cost)
			{
				State &there = copied[at + length];
				if (cost + more_copied(length) < there.cost) there = State{ cost + more_copied(length), back, at, length, run };
			};
			const Source again = here.rep ? source(data, base, at, here.rep) : Source{ nullptr, 0 };
			if (again.from)
			{
				int length = 0;
				while (at + length < size && length < again.room && again.from[length] == data[at + length]) length++;
				for (int part = 2; part <= length; part = part < 300 ? part + 1 : part < length ? min(length, part + 997) : length + 1) reach(part, here.rep, here.cost + 1);
			}
			int part = 2;
			for (const auto &[length, back] : matches)
				for (; part <= length; part = part < 300 ? part + 1 : part < length ? min(length, part + 997) : length + 1) reach(part, back, here.cost + ((back & 0xFFFF) < 256 ? 2 : 3));
		}
	}
	/* from the end back */
	struct Packet { int at, run, length, back; bool same; };
	vector<Packet> packets;
	int at = size, tail = 0;
	if (plain[size].cost < copied[size].cost) { tail = plain[size].run; at -= tail; }
	while (at)
	{
		const State &state = copied[at];
		const int begin = state.from - state.run;
		packets.push_back({ begin, state.run, state.length, state.rep, begin >= 0 && copied[begin].rep == state.rep });
		at = begin;
	}
	Bytes out;
	auto word = [&](int value) { out.push_back((uint8_t)value); out.push_back((uint8_t)(value >> 8)); };
	auto literals = [&](int from, int count, int token)
	{
		out.push_back((uint8_t)(token | min(count, 3) << 4));
		if (count >= 3) { out.push_back((uint8_t)min(count - 3, 255)); if (count >= 258) word(count); }
		out.insert(out.end(), data.begin() + from, data.begin() + from + count);
	};
	for (auto packet = packets.rbegin(); packet != packets.rend(); ++packet)
	{
		literals(packet->at, packet->run, (packet->same ? 0 : (packet->back & 0xFFFF) < 256 ? 0x40 : 0x80) | min(packet->length - 2, 15));
		if (!packet->same) { out.push_back((uint8_t)packet->back); if ((packet->back & 0xFFFF) >= 256) out.push_back((uint8_t)(packet->back >> 8)); }
		if (packet->length >= 17) { out.push_back((uint8_t)min(packet->length - 17, 255)); if (packet->length >= 272) word(packet->length); }
	}
	literals(size - tail, tail, 15); out.push_back(255); word(0);
	return out;
}

/* what unpack.s does */
static Bytes unpack(const Bytes &in, const Bytes &base)
{
	Bytes out(ROUND); copy(base.begin(), base.end(), out.begin()); size_t at = 0; int to = 0; int back = 0;
	auto word = [&] { const int value = in.at(at) | in.at(at + 1) << 8; at += 2; return value; };
	for (;;)
	{
		const int token = in.at(at++);
		int count = token >> 4 & 3;
		if (count == 3) { count += in.at(at++); if (count == 258) count = word(); }
		while (count--) out.at(to++) = in.at(at++);
		if (token >> 6 == 1) back = in.at(at++); else if (token >> 6 == 2) back = word();
		count = (token & 15) + 2;
		if (count == 17) { count += in.at(at++); if (count == 272) { count = word(); if (!count) { out.resize(to); return out; } } }
		while (count--) { out.at(to) = out[(to - back) & 0xFFFF]; to++; }
	}
}

int main(int argc, char **argv)
{
	for (int index = 1; index < argc; index++)
	{
		auto read = [](const string &name, Bytes &data)
		{
			FILE *file = fopen(name.c_str(), "rb"); int byte;
			if (!file) return false;
			while ((byte = getc(file)) != EOF) data.push_back((uint8_t)byte);
			fclose(file);
			return true;
		};
		Bytes data, base;
		if (!read(argv[index], data)) { perror(argv[index]); return 1; }
		read(string(argv[index]) + ".base", base);
		const Bytes packed = pack(data, base);
		if (data.size() > ROUND || base.size() > ROUND || unpack(packed, base) != data) { fprintf(stderr, "%s does not come out as it went in\n", argv[index]); return 1; }
		FILE *file = fopen((string(argv[index]) + ".pack").c_str(), "wb"); fwrite(packed.data(), 1, packed.size(), file); fclose(file);
	}
	return 0;
}
