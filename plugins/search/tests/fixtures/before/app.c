int old_name(int value);

int main(void) {
    old_name(1); old_name(2);
    /* Old_Name: the case counts only when the pattern has a capital */
    return old_name(3);
}
