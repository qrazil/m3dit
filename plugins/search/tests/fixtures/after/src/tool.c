int name_old$(int value) {
    return value;
}

int other(int value) {
    return name_old$(value) + 1;
}
