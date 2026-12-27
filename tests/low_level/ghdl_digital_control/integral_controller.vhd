-- The control is the sum of the errors divided by 8
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity integral_controller is
    port (
        clk     : in  std_logic;
        reset   : in  std_logic;
        error   : in  signed(15 downto 0);
        control : out signed(15 downto 0)
    );
end entity;

architecture rtl of integral_controller is
    signal total : signed(23 downto 0);
begin
    control <= resize(shift_right(total, 3), 16);

    process (clk)
    begin
        if rising_edge(clk) then
            if reset = '1' then
                total <= (others => '0');
            else
                total <= total + error;
            end if;
        end if;
    end process;
end architecture;
