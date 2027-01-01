# Fallback for remote hosts that do not know Ghostty's terminfo.
if [[ "$TERM" == "xterm-ghostty" ]] && ! infocmp "$TERM" >/dev/null 2>&1; then
  export TERM=xterm-256color
fi

# Shell options
setopt AUTO_CD
setopt CORRECT
setopt INTERACTIVE_COMMENTS
setopt NO_BEEP
setopt SHARE_HISTORY
setopt HIST_IGNORE_ALL_DUPS
setopt HIST_REDUCE_BLANKS
HISTSIZE=50000
SAVEHIST=50000

# OMZ
export ZSH="$HOME/.oh-my-zsh"
ZSH_THEME="jj"
ZSH_AUTOSUGGEST_STRATEGY=(history completion)
ZSH_AUTOSUGGEST_BUFFER_MAX_SIZE=20
plugins=(git zsh-autosuggestions zsh-syntax-highlighting globalias)
source $ZSH/oh-my-zsh.sh

# Terminal titles without the username@host prefix
ZSH_THEME_TERM_TITLE_IDLE="%~"
ZSH_THEME_TERM_TAB_TITLE_IDLE="%15<..<%~%<<"

# PATH
typeset -U path
export GOPATH="$HOME/go"
path=(
  $HOME/.opencode/bin
  /opt/homebrew/opt/ruby/bin
  $HOME/.local/bin
  $HOME/.cargo/bin
  $HOME/.bun/bin
  $GOPATH/bin
  $path
)

# Homebrew mirrors
export HOMEBREW_API_DOMAIN="https://mirrors.tuna.tsinghua.edu.cn/homebrew-bottles/api"
export HOMEBREW_BOTTLE_DOMAIN="https://mirrors.tuna.tsinghua.edu.cn/homebrew-bottles"
export HOMEBREW_AUTO_UPDATE_SECS=86400

bindkey '^[[Z' autosuggest-accept

# ZOXIDE
eval "$(zoxide init zsh)"

# EDITOR
export EDITOR="code --wait"
export VISUAL="$EDITOR"

# BAT
export BAT_THEME=ansi

# Aliases and functions
[[ -r ~/.zsh_aliases ]] && source ~/.zsh_aliases

# Local secrets
[[ -f ~/.zshenv.secret ]] && source ~/.zshenv.secret

# try
eval "$(ruby ~/.local/try.rb init ~/code/try)"

# bun completions
[ -s "$HOME/.bun/_bun" ] && source "$HOME/.bun/_bun"

# ripgrep config
export RIPGREP_CONFIG_PATH="$HOME/.config/ripgrep/config"
