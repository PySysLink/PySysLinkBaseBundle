-- Moving average of the last 2**LENGTH_BITS samples
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity moving_average is
    generic (LENGTH_BITS : positive := 2);
    port (
        clk     : in  std_logic;
        rst_n   : in  std_logic;
        enable  : in  std_logic;
        sample  : in  signed(11 downto 0);
        average : out signed(11 downto 0)
    );
end entity;

architecture rtl of moving_average is
    type memory is array (0 to 2**LENGTH_BITS - 1) of signed(11 downto 0);
    signal samples : memory;
begin
    process (all)
        variable total : signed(11 + LENGTH_BITS downto 0);
    begin
        total := (others => '0');
        for i in samples'range loop
            total := total + samples(i);
        end loop;
        average <= total(total'high downto LENGTH_BITS);
    end process;

    process (clk)
    begin
        if rising_edge(clk) then
            if rst_n = '0' then
                samples <= (others => (others => '0'));
            elsif enable = '1' then
                samples <= sample & samples(0 to samples'high - 1);
            end if;
        end if;
    end process;
end architecture;
