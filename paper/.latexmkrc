add_cus_dep('svg', 'pdf', 0, 'render_svg');

sub render_svg {
    my ($base) = @_;
    my ($python) = grep { -x $_ } ('.venv/bin/python', '../.venv/bin/python');
    $python //= 'python3';
    my $temporary = "$base-$$.pdf";
    my $status = system($python, '-m', 'cairosvg', "$base.svg", '-o', $temporary);
    if ($status == 0 && rename($temporary, "$base.pdf")) {
        return 0;
    }
    unlink($temporary);
    warn "Could not render $base.svg. Install CairoSVG in the paper environment.\n";
    return 1;
}
