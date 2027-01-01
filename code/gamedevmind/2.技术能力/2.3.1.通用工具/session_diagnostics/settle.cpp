#include <algorithm>
#include <cstdint>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>

void check(bool ok) {
    if (!ok) throw std::logic_error("unexpected settlement result");
}

// Round down once. The largest product is 2e9 * 50000, within int64_t.
int damage(int base, int bp, int hp) {
    if (base < 0 || base > 2000000000 || bp < 0 || bp > 50000 || hp < 0)
        throw std::invalid_argument("outside gameplay limits");
    const auto value = std::int64_t{base} * bp / 10000;
    return static_cast<int>(std::min<std::int64_t>(value, hp));
}

struct Room {
    static inline int destroyed = 0;
    bool open = true;
    int score = 0;
    ~Room() { ++destroyed; }
};

auto delayed(const std::shared_ptr<Room>& room) {
    return [observer = std::weak_ptr<Room>(room)] {
        auto current = observer.lock();
        if (!current || !current->open) return false;
        current->score += 8;
        return true;
    };
}

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    const std::string group = argv[1];
    if (group == "damage") {
        check(damage(0, 50000, 9) == 0);
        check(damage(3, 15000, 50) == 4);
        check(damage(5, 20000, 10) == 10);
        check(damage(2000000000, 50000, 90) == 90);
        bool rejected = false;
        try { damage(1, 50001, 9); }
        catch (const std::invalid_argument&) { rejected = true; }
        check(rejected);
        std::cout << "damage 5 passed: 0 4 10 90 rejected\n";
    } else if (group == "ownership") {
        auto room = std::make_shared<Room>();
        auto callback = delayed(room);
        check(callback() && room->score == 8);
        auto other = room;
        room->open = false;
        room.reset();
        check(!callback() && other->score == 8 && Room::destroyed == 0);
        other.reset();
        check(Room::destroyed == 1 && !callback());
        room = std::make_shared<Room>();
        check(!callback() && room->score == 0);
        std::cout << "ownership 4 passed: closed expired isolated\n";
    } else return 2;
}
